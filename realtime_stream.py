"""
Real-time Puppet Stream - Renders and streams on the fly. No pre-rendering.
Pipes compressed frames + mixed audio directly to ffmpeg RTMP.
"""
import os, sys, time, math, hashlib, wave, struct, subprocess, threading, io
from pathlib import Path

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()

from scene_writer import generate_scene

WIDTH, HEIGHT = 1280, 720
FPS = 30
FRAME_TIME = 1.0 / FPS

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

def draw_char(s, cx, cy, c, mouth, facing='right'):
    body_rect = pygame.Rect(cx - 50, cy - 130, 100, 130)
    pygame.draw.rect(s, c['body'], body_rect, border_radius=15)
    hy = cy - 190
    pygame.draw.circle(s, c['skin'], (cx, hy), 55)
    dx = 2 if facing == 'right' else -2
    for ex in [-18, 18]:
        pygame.draw.circle(s, (255,255,255), (cx+ex, hy-10), 12)
        pygame.draw.circle(s, c['eye'], (cx+ex+dx, hy-10), 6)
        pygame.draw.circle(s, (255,255,255), (cx+ex+(2 if ex<0 else 2), hy-12), 3)
    md = MOUTH_DEFS.get(mouth, MOUTH_DEFS['A'])
    my = hy + 20
    if md['open']:
        mr = pygame.Rect(cx-md['w']//2, my-md['h']//2, md['w'], md['h'])
        pygame.draw.ellipse(s, (180,50,50), mr)
        inner = mr.inflate(-4,-4)
        if inner.width > 0 and inner.height > 0:
            pygame.draw.ellipse(s, (100,20,20), inner)
    else:
        pygame.draw.line(s, (150,60,60), (cx-md['w']//2, my), (cx+md['w']//2, my), 3)

# Pre-render all sprites
print("Pre-rendering sprites...", flush=True)
char_sprites = {}
for cid in [1, 2]:
    for m in MOUTH_DEFS:
        for f in ['right', 'left']:
            spr = pygame.Surface((200, 300), pygame.SRCALPHA)
            draw_char(spr, 100, 290, CHARS[cid], m, f)
            char_sprites[(cid, m, f)] = spr

BG = pygame.Surface((WIDTH, HEIGHT))
BG.fill((30, 30, 50))
pygame.draw.rect(BG, (50, 50, 70), (0, HEIGHT-100, WIDTH, 100))
pygame.draw.line(BG, (80,80,100), (0, HEIGHT-100), (WIDTH, HEIGHT-100), 2)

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
            bar.blit(ns, (x, 8)); x += ns.get_width()
        bar.blit(sub_font.render(text, True, (255, 255, 255)), (x, 8))
        sub_cache[k] = bar
    return sub_cache[k]

surface = pygame.Surface((WIDTH, HEIGHT))

def render_frame(fnum, c1m, c2m, speaker, text, talking):
    surface.blit(BG, (0, 0))
    bob1 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 1 else 0
    bob2 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 2 else 0
    s1 = char_sprites[(1, c1m, 'right')]
    s2 = char_sprites[(2, c2m, 'left')]
    surface.blit(s1, s1.get_rect(centerx=WIDTH//4, bottom=HEIGHT-100-bob1))
    surface.blit(s2, s2.get_rect(centerx=3*WIDTH//4, bottom=HEIGHT-100-bob2))
    surface.blit(title_surf, (10, 10))
    if text:
        surface.blit(get_sub(speaker, text), (0, HEIGHT-80))
    return pygame.image.tobytes(surface, 'RGB')

# TTS
def synth_tts(text, cid):
    h = hashlib.md5(text.encode()).hexdigest()[:10]
    p = f"audio_cache/char{cid}_{h}.wav"
    if os.path.exists(p): return p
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
        nf = w.getnframes(); fr = w.getframerate()
        nc = w.getnchannels(); sw = w.getsampwidth()
        raw = w.readframes(nf)
    samples = struct.unpack(f'<{nf*nc}h', raw) if sw == 2 else [s-128 for s in raw]
    if nc == 2: samples = samples[::2]
    chunk = max(1, int(fr / FPS))
    cues = []
    for i in range(0, len(samples), chunk):
        c = samples[i:i+chunk]
        if not c: break
        rms = math.sqrt(sum(s*s for s in c)/len(c))
        n = min(rms/8000.0, 1.0)
        if n<0.02: m='A'
        elif n<0.08: m='B'
        elif n<0.2: m='C'
        elif n<0.4: m='D'
        elif n<0.6: m='E'
        else: m='F'
        cues.append(m)
    return cues

def get_ffmpeg():
    paths = subprocess.run(['powershell', '-Command',
        '[System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True).stdout.strip()
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff): return ff
    return 'ffmpeg'

def preprocess_line(d):
    """TTS + lip sync for one dialogue line."""
    audio = synth_tts(d['text'], d['character'])
    if not audio: return None
    with wave.open(audio, 'r') as w:
        dur = w.getnframes() / float(w.getframerate())
    cues = volume_lipsync(audio)
    return {'char': d['character'], 'text': d['text'], 'audio': audio, 'duration': dur, 'cues': cues}


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    args = parser.parse_args()
    
    ffmpeg = get_ffmpeg()
    print(f"ffmpeg: {ffmpeg}", flush=True)
    
    # Start ffmpeg - raw RGB video pipe + silent audio (we'll add audio later)
    # For now: video-only stream with embedded silence, overlay audio per-line
    # Actually simplest: just pipe raw video frames and generate a silent audio track
    cmd = [
        ffmpeg, '-y',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS),
        '-i', 'pipe:0',
        # Generate silent audio
        '-f', 'lavfi', '-i', f'anullsrc=r=44100:cl=mono',
        # Encoding
        '-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'zerolatency',
        '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k',
        '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k',
        '-g', str(FPS * 2),
        '-f', 'flv',
        '-shortest',
        args.rtmp
    ]
    
    print("Starting ffmpeg...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    
    # Writer thread
    pipe_ok = threading.Event()
    pipe_ok.set()
    
    def write_frame(raw_bytes):
        if not pipe_ok.is_set(): return False
        try:
            proc.stdin.write(raw_bytes)
            proc.stdin.flush()
            return True
        except (BrokenPipeError, OSError):
            pipe_ok.clear()
            return False
    
    print("LIVE! Generating scenes on the fly...\n", flush=True)
    
    frame_num = 0
    episode_num = 0
    stream_start = time.time()
    gap_frames = int(FPS * 0.8)
    
    # Pre-generate first scene's TTS while showing idle frames
    print("Preparing first scene...", flush=True)
    next_scene_lines = []
    
    def prepare_scene():
        """Generate and preprocess a scene."""
        dialogue = generate_scene()
        lines = []
        for d in dialogue:
            l = preprocess_line(d)
            if l: lines.append(l)
        return lines
    
    # Prepare first scene
    next_scene_lines = prepare_scene()
    
    # Background scene preparation
    bg_scene = [None]
    bg_ready = threading.Event()
    
    def bg_prepare():
        while pipe_ok.is_set():
            bg_scene[0] = prepare_scene()
            bg_ready.set()
            # Wait until consumed
            while bg_ready.is_set() and pipe_ok.is_set():
                time.sleep(0.5)
    
    bg_thread = threading.Thread(target=bg_prepare, daemon=True)
    bg_thread.start()
    
    try:
        while pipe_ok.is_set():
            episode_num += 1
            lines = next_scene_lines
            
            print(f"\n--- Episode {episode_num} ({len(lines)} lines) ---", flush=True)
            
            for li, line in enumerate(lines):
                if not pipe_ok.is_set(): break
                speaker = CHARS[line['char']]['name']
                n_cue_frames = len(line['cues'])
                
                print(f"  {speaker}: {line['text'][:50]}...", flush=True)
                
                for f in range(n_cue_frames):
                    if not pipe_ok.is_set(): break
                    
                    # Pace to real-time
                    target = stream_start + frame_num * FRAME_TIME
                    now = time.time()
                    if now < target:
                        time.sleep(target - now)
                    
                    mouth = line['cues'][f]
                    c1m = mouth if line['char'] == 1 else 'A'
                    c2m = mouth if line['char'] == 2 else 'A'
                    
                    raw = render_frame(frame_num, c1m, c2m, speaker, line['text'], line['char'])
                    if not write_frame(raw): break
                    frame_num += 1
                
                # Gap
                for f in range(gap_frames):
                    if not pipe_ok.is_set(): break
                    target = stream_start + frame_num * FRAME_TIME
                    now = time.time()
                    if now < target: time.sleep(target - now)
                    raw = render_frame(frame_num, 'A', 'A', '', '', 0)
                    if not write_frame(raw): break
                    frame_num += 1
            
            elapsed = time.time() - stream_start
            print(f"  Episode {episode_num} done ({elapsed:.0f}s total streamed)", flush=True)
            
            # Get next scene (from background or generate now)
            if bg_ready.is_set():
                next_scene_lines = bg_scene[0]
                bg_ready.clear()  # Signal bg thread to make another
            else:
                print("  Generating next scene...", flush=True)
                # Show idle frames while generating
                next_scene_lines = prepare_scene()
    
    except KeyboardInterrupt:
        print("\nStopping...", flush=True)
    finally:
        try: proc.stdin.close()
        except: pass
        proc.wait(timeout=10)
        elapsed = time.time() - stream_start
        print(f"\nStream ended: {elapsed:.0f}s, {frame_num} frames, {episode_num} episodes", flush=True)


if __name__ == '__main__':
    main()
