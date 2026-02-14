"""
Puppet Stream - Headless renderer that pipes directly to ffmpeg for RTMP streaming.
No OBS needed, no display needed. Just text → puppets → YouTube/Twitch.

Usage:
  python stream.py --rtmp "rtmp://a.rtmp.youtube.com/live2/YOUR-STREAM-KEY"
  python stream.py --test   # Renders to test_output.mp4 instead of streaming
"""
import os
import sys
import time
import json
import wave
import struct
import subprocess
import argparse
import math
from pathlib import Path

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)

# Use SDL dummy driver for headless rendering
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()

# ============================================================
# CONFIG
# ============================================================
WIDTH, HEIGHT = 1280, 720
FPS = 30
BG_COLOR = (30, 30, 50)
FLOOR_COLOR = (50, 50, 70)
FLOOR_LINE_COLOR = (80, 80, 100)

SAMPLE_DIALOGUE = [
    {"character": 1, "text": "Hey there! Welcome to the puppet show!"},
    {"character": 2, "text": "Thanks! It's great to be here. What are we talking about today?"},
    {"character": 1, "text": "We're going to discuss the meaning of life, the universe, and everything."},
    {"character": 2, "text": "Oh wow, that's quite the topic. I think the answer is forty two."},
    {"character": 1, "text": "That's what they say! But what's the actual question?"},
    {"character": 2, "text": "Nobody knows. That's the whole point, isn't it?"},
    {"character": 1, "text": "Fair enough. Well, thanks for watching everyone!"},
    {"character": 2, "text": "See you next time! Don't forget to like and subscribe!"},
]

# Mouth shape definitions
MOUTH_DEFS = {
    'A': {'w': 20, 'h': 3, 'open': False},
    'B': {'w': 22, 'h': 8, 'open': True},
    'C': {'w': 28, 'h': 14, 'open': True},
    'D': {'w': 30, 'h': 20, 'open': True},
    'E': {'w': 18, 'h': 14, 'open': True},
    'F': {'w': 14, 'h': 12, 'open': True},
}

CHARACTERS_CONFIG = {
    1: {'body': (70, 130, 230), 'skin': (255, 220, 185), 'eye': (40, 40, 40), 'name': 'Blue'},
    2: {'body': (230, 70, 70), 'skin': (240, 200, 170), 'eye': (40, 40, 40), 'name': 'Red'},
}


# ============================================================
# RENDERING
# ============================================================
def draw_character(surface, cx, cy, colors, mouth_shape, facing='right'):
    """Draw a character at position (cx, cy) with given mouth shape."""
    # Body
    body_rect = pygame.Rect(cx - 50, cy - 130, 100, 130)
    pygame.draw.rect(surface, colors['body'], body_rect, border_radius=15)
    
    # Head
    head_y = cy - 190
    pygame.draw.circle(surface, colors['skin'], (cx, head_y), 55)
    
    # Eyes
    ex_off = -18 if facing == 'right' else 18
    pygame.draw.circle(surface, (255, 255, 255), (cx - 18, head_y - 10), 12)
    pygame.draw.circle(surface, (255, 255, 255), (cx + 18, head_y - 10), 12)
    pygame.draw.circle(surface, colors['eye'], (cx - 18 + (2 if facing == 'right' else -2), head_y - 10), 6)
    pygame.draw.circle(surface, colors['eye'], (cx + 18 + (2 if facing == 'right' else -2), head_y - 10), 6)
    pygame.draw.circle(surface, (255, 255, 255), (cx - 16, head_y - 12), 3)
    pygame.draw.circle(surface, (255, 255, 255), (cx + 20, head_y - 12), 3)
    
    # Mouth
    md = MOUTH_DEFS.get(mouth_shape, MOUTH_DEFS['A'])
    mouth_y = head_y + 20
    if md['open']:
        mouth_rect = pygame.Rect(cx - md['w']//2, mouth_y - md['h']//2, md['w'], md['h'])
        pygame.draw.ellipse(surface, (180, 50, 50), mouth_rect)
        inner = mouth_rect.inflate(-4, -4)
        if inner.width > 0 and inner.height > 0:
            pygame.draw.ellipse(surface, (100, 20, 20), inner)
    else:
        pygame.draw.line(surface, (150, 60, 60),
                        (cx - md['w']//2, mouth_y), (cx + md['w']//2, mouth_y), 3)


# Pre-rendered font cache
_font_cache = {}
_subtitle_cache = {}

def _get_font(name, size, bold=False):
    key = (name, size, bold)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.SysFont(name, size, bold=bold)
    return _font_cache[key]

def _get_subtitle(speaker, text):
    """Cache rendered subtitle surfaces."""
    key = (speaker, text)
    if key not in _subtitle_cache:
        font = _get_font('segoeui', 24, bold=True)
        parts = []
        if speaker:
            name_surf = font.render(f"{speaker}: ", True, (255, 220, 100))
            parts.append(('name', name_surf))
        text_surf = font.render(text, True, (255, 255, 255))
        parts.append(('text', text_surf))
        
        bar = pygame.Surface((WIDTH, 60), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 180))
        x = 20
        for kind, surf in parts:
            bar.blit(surf, (x, 8))
            x += surf.get_width()
        _subtitle_cache[key] = bar
    return _subtitle_cache[key]


# Pre-render title
_title_surf = None
def _get_title():
    global _title_surf
    if _title_surf is None:
        font = _get_font('segoeui', 18)
        _title_surf = font.render("Puppet Stream", True, (120, 120, 150))
    return _title_surf


# Pre-render character sprites for each mouth shape and facing
_char_sprites = {}
def _get_char_sprite(char_id, mouth, facing):
    key = (char_id, mouth, facing)
    if key not in _char_sprites:
        s = pygame.Surface((200, 300), pygame.SRCALPHA)
        colors = CHARACTERS_CONFIG[char_id]
        draw_character(s, 100, 290, colors, mouth, facing)
        _char_sprites[key] = s
    return _char_sprites[key]


def render_frame(surface, frame_num, char1_mouth, char2_mouth, subtitle_speaker, subtitle_text, talking_char):
    """Render a single frame to the surface (optimized with caching)."""
    surface.fill(BG_COLOR)
    
    # Floor
    pygame.draw.rect(surface, FLOOR_COLOR, (0, HEIGHT - 100, WIDTH, 100))
    pygame.draw.line(surface, FLOOR_LINE_COLOR, (0, HEIGHT - 100), (WIDTH, HEIGHT - 100), 2)
    
    # Gentle bob for talking character
    bob1 = int(3 * abs(math.sin(frame_num * 0.15))) if talking_char == 1 else 0
    bob2 = int(3 * abs(math.sin(frame_num * 0.15))) if talking_char == 2 else 0
    
    # Characters (pre-rendered sprites)
    s1 = _get_char_sprite(1, char1_mouth, 'right')
    s2 = _get_char_sprite(2, char2_mouth, 'left')
    r1 = s1.get_rect(centerx=WIDTH // 4, bottom=HEIGHT - 100 - bob1)
    r2 = s2.get_rect(centerx=3 * WIDTH // 4, bottom=HEIGHT - 100 - bob2)
    surface.blit(s1, r1)
    surface.blit(s2, r2)
    
    # Title
    surface.blit(_get_title(), (10, 10))
    
    # Subtitle bar (pre-rendered)
    if subtitle_text:
        bar = _get_subtitle(subtitle_speaker, subtitle_text)
        surface.blit(bar, (0, HEIGHT - 80))


# ============================================================
# AUDIO / LIP SYNC
# ============================================================
def synthesize_windows_tts(text, character_id, output_path):
    """Windows SAPI TTS."""
    if os.path.exists(output_path):
        return output_path
    safe_text = text.replace('"', "'").replace('`', "'")
    ps_script = f'''
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = $synth.GetInstalledVoices() | Where-Object {{ $_.Enabled }}
$voiceIdx = {character_id - 1} % $voices.Count
$synth.SelectVoice($voices[$voiceIdx].VoiceInfo.Name)
$synth.Rate = {'-1' if character_id == 2 else '0'}
$synth.SetOutputToWaveFile("{output_path.replace(os.sep, '/')}")
$synth.Speak("{safe_text}")
$synth.Dispose()
'''
    result = subprocess.run(['powershell', '-Command', ps_script],
                          capture_output=True, timeout=30)
    if os.path.exists(output_path):
        return output_path
    print(f"TTS failed: {result.stderr.decode()}")
    return None


def get_wav_duration(path):
    with wave.open(path, 'r') as w:
        return w.getnframes() / float(w.getframerate())


def analyze_volume_lipsync(wav_path):
    """Simple volume-based lip sync."""
    with wave.open(wav_path, 'r') as w:
        n_frames = w.getnframes()
        framerate = w.getframerate()
        n_channels = w.getnchannels()
        sampwidth = w.getsampwidth()
        raw = w.readframes(n_frames)
    
    if sampwidth == 2:
        samples = struct.unpack(f'<{n_frames * n_channels}h', raw)
    else:
        samples = [s - 128 for s in raw]
    
    if n_channels == 2:
        samples = samples[::2]
    
    chunk_ms = 1.0 / FPS  # One entry per frame
    chunk_size = max(1, int(framerate * chunk_ms))
    cues = []
    
    for i in range(0, len(samples), chunk_size):
        chunk = samples[i:i + chunk_size]
        if not chunk:
            break
        rms = math.sqrt(sum(s * s for s in chunk) / len(chunk))
        normalized = min(rms / 8000.0, 1.0)
        
        if normalized < 0.02:
            mouth = 'A'
        elif normalized < 0.08:
            mouth = 'B'
        elif normalized < 0.2:
            mouth = 'C'
        elif normalized < 0.4:
            mouth = 'D'
        elif normalized < 0.6:
            mouth = 'E'
        else:
            mouth = 'F'
        
        cues.append(mouth)
    
    return cues


# ============================================================
# MAIN PIPELINE
# ============================================================
def preprocess_dialogue(dialogue):
    """Generate all audio and lip sync data."""
    os.makedirs('audio_cache', exist_ok=True)
    
    processed = []
    for i, line in enumerate(dialogue):
        print(f"  [{i+1}/{len(dialogue)}] Char {line['character']}: {line['text'][:50]}...")
        
        import hashlib
        text_hash = hashlib.md5(line['text'].encode()).hexdigest()[:10]
        audio_path = f"audio_cache/char{line['character']}_{text_hash}.wav"
        
        audio_path = synthesize_windows_tts(line['text'], line['character'], audio_path)
        if not audio_path:
            print(f"    SKIP - TTS failed")
            continue
        
        duration = get_wav_duration(audio_path)
        mouth_cues = analyze_volume_lipsync(audio_path)
        
        processed.append({
            'character': line['character'],
            'text': line['text'],
            'audio_path': audio_path,
            'duration': duration,
            'mouth_cues': mouth_cues,  # One mouth shape per frame
        })
        print(f"    OK - {duration:.1f}s, {len(mouth_cues)} frames")
    
    return processed


def concat_audio_files(processed_lines, gap_seconds=0.8):
    """Concatenate all audio files with gaps into one WAV for the stream audio track."""
    output_path = 'audio_cache/_full_dialogue.wav'
    
    # Read first file to get format
    with wave.open(processed_lines[0]['audio_path'], 'r') as w:
        params = w.getparams()
        framerate = params.framerate
        sampwidth = params.sampwidth
        nchannels = params.nchannels
    
    gap_frames = int(framerate * gap_seconds)
    gap_data = b'\x00' * (gap_frames * sampwidth * nchannels)
    
    with wave.open(output_path, 'w') as out:
        out.setparams(params)
        for i, line in enumerate(processed_lines):
            with wave.open(line['audio_path'], 'r') as w:
                out.writeframes(w.readframes(w.getnframes()))
            if i < len(processed_lines) - 1:
                out.writeframes(gap_data)
    
    return output_path


def run_stream(dialogue, rtmp_url=None, test_output=None, loop=True):
    """Main streaming pipeline."""
    print("Puppet Stream - Headless RTMP Streamer", flush=True)
    print("=" * 45, flush=True)
    
    # Generate sprites if needed
    if not os.path.exists('sprites/char1/mouth_A.png'):
        print("\nGenerating character sprites...")
        import generate_sprites
        generate_sprites.main()
    
    # Preprocess
    print("\nGenerating speech & lip sync...")
    processed = preprocess_dialogue(dialogue)
    if not processed:
        print("ERROR: No dialogue could be processed!")
        return
    
    # Concatenate audio
    print("\nBuilding audio track...")
    full_audio = concat_audio_files(processed)
    total_duration = sum(p['duration'] for p in processed) + 0.8 * (len(processed) - 1)
    print(f"Total dialogue: {total_duration:.1f}s")
    
    # Set up ffmpeg
    if test_output:
        print(f"\nRendering to {test_output}...")
        ffmpeg_cmd = [
            'ffmpeg', '-y',
            # Video input (raw frames from pygame)
            '-f', 'rawvideo', '-pix_fmt', 'rgb24',
            '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS),
            '-i', 'pipe:0',
            # Audio input
            '-i', full_audio,
            # Encoding
            '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k',
            '-shortest',
            test_output
        ]
    elif rtmp_url:
        print(f"\nStreaming to RTMP...")
        ffmpeg_cmd = [
            'ffmpeg', '-y',
            # Video input
            '-f', 'rawvideo', '-pix_fmt', 'rgb24',
            '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS),
            '-i', 'pipe:0',
            # Audio input
            '-i', full_audio,
            # Encoding for streaming
            '-c:v', 'libx264', '-preset', 'veryfast',
            '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k',
            '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k',
            '-g', str(FPS * 2),  # Keyframe every 2 seconds
            '-f', 'flv',
            '-shortest',
            rtmp_url
        ]
    else:
        print("ERROR: Need --rtmp URL or --test flag")
        return
    
    # Refresh PATH for ffmpeg
    env = os.environ.copy()
    machine_path = subprocess.run(
        ['powershell', '-Command', '[System.Environment]::GetEnvironmentVariable("Path","Machine")'],
        capture_output=True, text=True
    ).stdout.strip()
    user_path = subprocess.run(
        ['powershell', '-Command', '[System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True
    ).stdout.strip()
    env['PATH'] = machine_path + ';' + user_path + ';' + env.get('PATH', '')
    
    ffmpeg_proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env
    )
    
    print("Rendering frames...\n")
    
    # Create render surface
    surface = pygame.Surface((WIDTH, HEIGHT))
    
    gap_frames = int(FPS * 0.8)
    frame_num = 0
    
    try:
        while True:  # Loop support
            for line_idx, line in enumerate(processed):
                n_frames = len(line['mouth_cues'])
                char_id = line['character']
                speaker = CHARACTERS_CONFIG[char_id]['name']
                
                for f in range(n_frames):
                    mouth = line['mouth_cues'][f]
                    
                    c1_mouth = mouth if char_id == 1 else 'A'
                    c2_mouth = mouth if char_id == 2 else 'A'
                    
                    render_frame(surface, frame_num, c1_mouth, c2_mouth,
                               speaker, line['text'], char_id)
                    
                    # Get raw pixels and send to ffmpeg
                    raw = pygame.image.tobytes(surface, 'RGB')
                    try:
                        ffmpeg_proc.stdin.write(raw)
                    except BrokenPipeError:
                        print("ffmpeg pipe closed")
                        break
                    
                    frame_num += 1
                    
                    if frame_num % (FPS * 5) == 0:
                        elapsed = frame_num / FPS
                        print(f"  Frame {frame_num} ({elapsed:.0f}s rendered)")
                
                # Gap between lines
                for f in range(gap_frames):
                    render_frame(surface, frame_num, 'A', 'A', '', '', 0)
                    raw = pygame.image.tobytes(surface, 'RGB')
                    try:
                        ffmpeg_proc.stdin.write(raw)
                    except BrokenPipeError:
                        break
                    frame_num += 1
            
            if not loop:
                break
            print("  --- Looping dialogue ---")
    
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        ffmpeg_proc.stdin.close()
        ffmpeg_proc.wait(timeout=30)
        stderr = ffmpeg_proc.stderr.read().decode()
        if ffmpeg_proc.returncode != 0:
            print(f"ffmpeg exited with code {ffmpeg_proc.returncode}")
            # Show last few lines of ffmpeg output
            for line in stderr.split('\n')[-10:]:
                if line.strip():
                    print(f"  ffmpeg: {line.strip()}")
        else:
            print("Done!")


def main():
    parser = argparse.ArgumentParser(description='Puppet Stream - Direct RTMP streaming')
    parser.add_argument('--rtmp', type=str, help='RTMP URL (e.g. rtmp://a.rtmp.youtube.com/live2/KEY)')
    parser.add_argument('--test', action='store_true', help='Render to test_output.mp4 instead of streaming')
    parser.add_argument('--dialogue', type=str, help='Path to dialogue JSON file')
    parser.add_argument('--no-loop', action='store_true', help='Play once instead of looping')
    args = parser.parse_args()
    
    dialogue = SAMPLE_DIALOGUE
    if args.dialogue:
        with open(args.dialogue, 'r') as f:
            dialogue = json.load(f)
    
    if args.test:
        run_stream(dialogue, test_output='test_output.mp4', loop=False)
    elif args.rtmp:
        run_stream(dialogue, rtmp_url=args.rtmp, loop=True)
    else:
        print("Usage:")
        print("  python stream.py --test              # Render test video")
        print("  python stream.py --rtmp URL          # Stream to YouTube/Twitch")
        print("\nRunning test render...")
        run_stream(dialogue, test_output='test_output.mp4', loop=False)


if __name__ == '__main__':
    main()
