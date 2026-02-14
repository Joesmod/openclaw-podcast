"""
Puppet Stream LIVE - Real-time rendering piped to ffmpeg RTMP.
No pre-rendering, no frame files. Generates frames on the fly.

Usage:
  python stream_live.py --rtmp "rtmp://x.rtmp.youtube.com/live2/KEY"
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
import hashlib
import threading
import queue
from pathlib import Path

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()

WIDTH, HEIGHT = 1280, 720
FPS = 30
FRAME_TIME = 1.0 / FPS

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

MOUTH_DEFS = {
    'A': {'w': 20, 'h': 3, 'open': False},
    'B': {'w': 22, 'h': 8, 'open': True},
    'C': {'w': 28, 'h': 14, 'open': True},
    'D': {'w': 30, 'h': 20, 'open': True},
    'E': {'w': 18, 'h': 14, 'open': True},
    'F': {'w': 14, 'h': 12, 'open': True},
}

CHARS = {
    1: {'body': (70, 130, 230), 'skin': (255, 220, 185), 'eye': (40, 40, 40), 'name': 'Blue'},
    2: {'body': (230, 70, 70), 'skin': (240, 200, 170), 'eye': (40, 40, 40), 'name': 'Red'},
}


# ============================================================
# PRE-RENDER ALL STATIC ASSETS
# ============================================================
def draw_char(s, cx, cy, c, mouth, facing='right'):
    body_rect = pygame.Rect(cx - 50, cy - 130, 100, 130)
    pygame.draw.rect(s, c['body'], body_rect, border_radius=15)
    hy = cy - 190
    pygame.draw.circle(s, c['skin'], (cx, hy), 55)
    dx = 2 if facing == 'right' else -2
    pygame.draw.circle(s, (255, 255, 255), (cx - 18, hy - 10), 12)
    pygame.draw.circle(s, (255, 255, 255), (cx + 18, hy - 10), 12)
    pygame.draw.circle(s, c['eye'], (cx - 18 + dx, hy - 10), 6)
    pygame.draw.circle(s, c['eye'], (cx + 18 + dx, hy - 10), 6)
    pygame.draw.circle(s, (255, 255, 255), (cx - 16, hy - 12), 3)
    pygame.draw.circle(s, (255, 255, 255), (cx + 20, hy - 12), 3)
    md = MOUTH_DEFS.get(mouth, MOUTH_DEFS['A'])
    my = hy + 20
    if md['open']:
        mr = pygame.Rect(cx - md['w'] // 2, my - md['h'] // 2, md['w'], md['h'])
        pygame.draw.ellipse(s, (180, 50, 50), mr)
        inner = mr.inflate(-4, -4)
        if inner.width > 0 and inner.height > 0:
            pygame.draw.ellipse(s, (100, 20, 20), inner)
    else:
        pygame.draw.line(s, (150, 60, 60), (cx - md['w'] // 2, my), (cx + md['w'] // 2, my), 3)

# Pre-render character sprites
char_sprites = {}
for cid in [1, 2]:
    for m in MOUTH_DEFS:
        for f in ['right', 'left']:
            spr = pygame.Surface((200, 300), pygame.SRCALPHA)
            draw_char(spr, 100, 290, CHARS[cid], m, f)
            char_sprites[(cid, m, f)] = spr

title_font = pygame.font.SysFont('segoeui', 18)
title_surf = title_font.render("Puppet Stream", True, (120, 120, 150))
sub_font = pygame.font.SysFont('segoeui', 24, bold=True)
sub_cache = {}

def get_sub(speaker, text):
    k = (speaker, text)
    if k not in sub_cache:
        bar = pygame.Surface((WIDTH, 60), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 180))
        x = 20
        if speaker:
            ns = sub_font.render(f"{speaker}: ", True, (255, 220, 100))
            bar.blit(ns, (x, 8))
            x += ns.get_width()
        ts = sub_font.render(text, True, (255, 255, 255))
        bar.blit(ts, (x, 8))
        sub_cache[k] = bar
    return sub_cache[k]

# Pre-render a blank "idle" frame  
BG_SURFACE = pygame.Surface((WIDTH, HEIGHT))
BG_SURFACE.fill((30, 30, 50))
pygame.draw.rect(BG_SURFACE, (50, 50, 70), (0, HEIGHT - 100, WIDTH, 100))
pygame.draw.line(BG_SURFACE, (80, 80, 100), (0, HEIGHT - 100), (WIDTH, HEIGHT - 100), 2)


def render_frame(surface, fnum, c1m, c2m, speaker, text, talking):
    surface.blit(BG_SURFACE, (0, 0))
    
    bob1 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 1 else 0
    bob2 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 2 else 0
    
    s1 = char_sprites[(1, c1m, 'right')]
    s2 = char_sprites[(2, c2m, 'left')]
    r1 = s1.get_rect(centerx=WIDTH // 4, bottom=HEIGHT - 100 - bob1)
    r2 = s2.get_rect(centerx=3 * WIDTH // 4, bottom=HEIGHT - 100 - bob2)
    surface.blit(s1, r1)
    surface.blit(s2, r2)
    surface.blit(title_surf, (10, 10))
    
    if text:
        surface.blit(get_sub(speaker, text), (0, HEIGHT - 80))


# ============================================================
# TTS + LIP SYNC
# ============================================================
def synth_tts(text, cid):
    h = hashlib.md5(text.encode()).hexdigest()[:10]
    p = f"audio_cache/char{cid}_{h}.wav"
    if os.path.exists(p):
        return p
    os.makedirs('audio_cache', exist_ok=True)
    safe = text.replace('"', "'").replace('`', "'")
    ps = f'''
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$v = $s.GetInstalledVoices() | Where-Object {{ $_.Enabled }}
$s.SelectVoice($v[{cid - 1} % $v.Count].VoiceInfo.Name)
$s.Rate = {'-1' if cid == 2 else '0'}
$s.SetOutputToWaveFile("{p.replace(os.sep, '/')}")
$s.Speak("{safe}")
$s.Dispose()
'''
    subprocess.run(['powershell', '-Command', ps], capture_output=True, timeout=30)
    return p if os.path.exists(p) else None


def volume_lipsync(wav_path):
    with wave.open(wav_path, 'r') as w:
        nf = w.getnframes()
        fr = w.getframerate()
        nc = w.getnchannels()
        sw = w.getsampwidth()
        raw = w.readframes(nf)
    if sw == 2:
        samples = struct.unpack(f'<{nf * nc}h', raw)
    else:
        samples = [s - 128 for s in raw]
    if nc == 2:
        samples = samples[::2]
    chunk = max(1, int(fr / FPS))
    cues = []
    for i in range(0, len(samples), chunk):
        c = samples[i:i + chunk]
        if not c:
            break
        rms = math.sqrt(sum(s * s for s in c) / len(c))
        n = min(rms / 8000.0, 1.0)
        if n < 0.02: m = 'A'
        elif n < 0.08: m = 'B'
        elif n < 0.2: m = 'C'
        elif n < 0.4: m = 'D'
        elif n < 0.6: m = 'E'
        else: m = 'F'
        cues.append(m)
    return cues


def concat_audio(lines, gap=0.8):
    """Concat all audio files with gaps, return raw PCM data + params."""
    with wave.open(lines[0]['audio'], 'r') as w:
        params = w.getparams()
    
    all_pcm = bytearray()
    gap_data = b'\x00' * int(params.framerate * gap * params.sampwidth * params.nchannels)
    
    for i, l in enumerate(lines):
        with wave.open(l['audio'], 'r') as w:
            all_pcm.extend(w.readframes(w.getnframes()))
        if i < len(lines) - 1:
            all_pcm.extend(gap_data)
    
    return bytes(all_pcm), params


def get_ffmpeg():
    paths = subprocess.run(
        ['powershell', '-Command',
         '[System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True
    ).stdout.strip()
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff):
            return ff
    return 'ffmpeg'


# ============================================================
# LIVE STREAM
# ============================================================
def stream_live(dialogue, rtmp_url):
    print("=== Puppet Stream LIVE ===", flush=True)
    
    # Preprocess dialogue
    print("\n[1/2] Generating speech...", flush=True)
    lines = []
    for i, d in enumerate(dialogue):
        print(f"  {i+1}/{len(dialogue)}: {d['text'][:50]}...", flush=True)
        audio = synth_tts(d['text'], d['character'])
        if not audio:
            continue
        with wave.open(audio, 'r') as w:
            dur = w.getnframes() / float(w.getframerate())
        cues = volume_lipsync(audio)
        lines.append({
            'char': d['character'],
            'text': d['text'],
            'audio': audio,
            'duration': dur,
            'cues': cues
        })
        print(f"    OK {dur:.1f}s ({len(cues)} frames)", flush=True)
    
    if not lines:
        print("ERROR: No dialogue!", flush=True)
        return
    
    # Build concatenated audio as WAV file (looped a few times)
    LOOP_COUNT = 100  # Stream for a long time
    
    # Save one pass of audio as WAV
    pcm_data, params = concat_audio(lines)
    one_pass_wav = 'audio_cache/_one_pass.wav'
    with wave.open(one_pass_wav, 'w') as w:
        w.setparams(params)
        w.writeframes(pcm_data)
    
    one_pass_duration = len(pcm_data) / (params.framerate * params.sampwidth * params.nchannels)
    total_frames_one_pass = int(one_pass_duration * FPS)
    gap_frames = int(0.8 * FPS)  # frames of silence between lines
    
    print(f"\n  One pass: {one_pass_duration:.1f}s, {total_frames_one_pass} frames", flush=True)
    print(f"  Will loop {LOOP_COUNT} times (~{one_pass_duration * LOOP_COUNT / 60:.0f} min)", flush=True)
    
    # Build looped audio file
    looped_wav = 'audio_cache/_looped.wav'
    with wave.open(looped_wav, 'w') as w:
        w.setparams(params)
        for _ in range(LOOP_COUNT):
            w.writeframes(pcm_data)
    
    # Start ffmpeg with video pipe + audio file
    print(f"\n[2/2] Starting live stream to RTMP...", flush=True)
    ffmpeg = get_ffmpeg()
    
    cmd = [
        ffmpeg, '-y',
        # Video: raw frames from pipe
        '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS),
        '-i', 'pipe:0',
        # Audio: pre-built looped WAV
        '-i', looped_wav,
        # Encoding
        '-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'zerolatency',
        '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k',
        '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k',
        '-g', str(FPS * 2),
        '-f', 'flv',
        '-shortest',
        rtmp_url
    ]
    
    ffmpeg_proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    
    # Writer thread to avoid blocking
    frame_queue = queue.Queue(maxsize=60)  # Buffer ~2 seconds
    write_error = threading.Event()
    
    def writer_thread():
        try:
            while True:
                data = frame_queue.get()
                if data is None:
                    break
                ffmpeg_proc.stdin.write(data)
        except (BrokenPipeError, OSError):
            write_error.set()
        finally:
            try:
                ffmpeg_proc.stdin.close()
            except:
                pass
    
    writer = threading.Thread(target=writer_thread, daemon=True)
    writer.start()
    
    print("LIVE! Streaming...", flush=True)
    
    surface = pygame.Surface((WIDTH, HEIGHT))
    frame_num = 0
    loop_num = 0
    stream_start = time.time()
    
    try:
        for loop_num in range(LOOP_COUNT):
            if write_error.is_set():
                break
            
            for line in lines:
                if write_error.is_set():
                    break
                    
                speaker = CHARS[line['char']]['name']
                n_cue_frames = len(line['cues'])
                
                # Render frames for this line
                for f in range(n_cue_frames):
                    if write_error.is_set():
                        break
                    
                    # Real-time pacing
                    target_time = stream_start + frame_num * FRAME_TIME
                    now = time.time()
                    if now < target_time:
                        time.sleep(target_time - now)
                    
                    mouth = line['cues'][f]
                    c1m = mouth if line['char'] == 1 else 'A'
                    c2m = mouth if line['char'] == 2 else 'A'
                    
                    render_frame(surface, frame_num, c1m, c2m, speaker, line['text'], line['char'])
                    raw = pygame.image.tobytes(surface, 'RGB')
                    
                    try:
                        frame_queue.put(raw, timeout=5)
                    except queue.Full:
                        print("  WARNING: Frame queue full, dropping frame", flush=True)
                    
                    frame_num += 1
                
                # Gap between lines
                for f in range(gap_frames):
                    if write_error.is_set():
                        break
                    target_time = stream_start + frame_num * FRAME_TIME
                    now = time.time()
                    if now < target_time:
                        time.sleep(target_time - now)
                    
                    render_frame(surface, frame_num, 'A', 'A', '', '', 0)
                    raw = pygame.image.tobytes(surface, 'RGB')
                    try:
                        frame_queue.put(raw, timeout=5)
                    except queue.Full:
                        pass
                    frame_num += 1
            
            elapsed = time.time() - stream_start
            print(f"  Loop {loop_num + 1} complete ({elapsed:.0f}s streamed)", flush=True)
    
    except KeyboardInterrupt:
        print("\nStopping stream...", flush=True)
    finally:
        frame_queue.put(None)  # Signal writer to stop
        writer.join(timeout=10)
        ffmpeg_proc.wait(timeout=30)
        elapsed = time.time() - stream_start
        print(f"\nStream ended after {elapsed:.0f}s ({frame_num} frames, {loop_num + 1} loops)", flush=True)
        
        stderr = ffmpeg_proc.stderr.read().decode(errors='replace')
        if ffmpeg_proc.returncode and ffmpeg_proc.returncode != 0:
            for line in stderr.split('\n')[-5:]:
                if line.strip():
                    print(f"  ffmpeg: {line.strip()}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    parser.add_argument('--dialogue', type=str)
    args = parser.parse_args()
    
    dialogue = SAMPLE_DIALOGUE
    if args.dialogue:
        with open(args.dialogue) as f:
            dialogue = json.load(f)
    
    stream_live(dialogue, args.rtmp)


if __name__ == '__main__':
    main()
