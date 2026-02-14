"""
Puppet Stream v2 - Renders frames to disk then uses ffmpeg to create video.
More reliable than piping raw frames.

Usage:
  python stream2.py --test              # Render test_output.mp4
  python stream2.py --rtmp URL          # Stream to RTMP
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
import shutil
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
BG_COLOR = (30, 30, 50)
FLOOR_COLOR = (50, 50, 70)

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


def draw_char(s, cx, cy, c, mouth, facing='right'):
    body_rect = pygame.Rect(cx - 50, cy - 130, 100, 130)
    pygame.draw.rect(s, c['body'], body_rect, border_radius=15)
    hy = cy - 190
    pygame.draw.circle(s, c['skin'], (cx, hy), 55)
    dx = 2 if facing == 'right' else -2
    pygame.draw.circle(s, (255,255,255), (cx-18, hy-10), 12)
    pygame.draw.circle(s, (255,255,255), (cx+18, hy-10), 12)
    pygame.draw.circle(s, c['eye'], (cx-18+dx, hy-10), 6)
    pygame.draw.circle(s, c['eye'], (cx+18+dx, hy-10), 6)
    pygame.draw.circle(s, (255,255,255), (cx-16, hy-12), 3)
    pygame.draw.circle(s, (255,255,255), (cx+20, hy-12), 3)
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


# Pre-render character sprites
char_sprites = {}
for cid in [1, 2]:
    for m in MOUTH_DEFS:
        for f in ['right', 'left']:
            spr = pygame.Surface((200, 300), pygame.SRCALPHA)
            draw_char(spr, 100, 290, CHARS[cid], m, f)
            char_sprites[(cid, m, f)] = spr

# Pre-render title
title_font = pygame.font.SysFont('segoeui', 18)
title_surf = title_font.render("Puppet Stream", True, (120, 120, 150))

# Pre-render subtitle bars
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


def render_frame(surface, fnum, c1m, c2m, speaker, text, talking):
    surface.fill(BG_COLOR)
    pygame.draw.rect(surface, FLOOR_COLOR, (0, HEIGHT-100, WIDTH, 100))
    pygame.draw.line(surface, (80,80,100), (0, HEIGHT-100), (WIDTH, HEIGHT-100), 2)
    
    bob1 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 1 else 0
    bob2 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 2 else 0
    
    s1 = char_sprites[(1, c1m, 'right')]
    s2 = char_sprites[(2, c2m, 'left')]
    r1 = s1.get_rect(centerx=WIDTH//4, bottom=HEIGHT-100-bob1)
    r2 = s2.get_rect(centerx=3*WIDTH//4, bottom=HEIGHT-100-bob2)
    surface.blit(s1, r1)
    surface.blit(s2, r2)
    surface.blit(title_surf, (10, 10))
    
    if text:
        surface.blit(get_sub(speaker, text), (0, HEIGHT-80))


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
        c = samples[i:i+chunk]
        if not c: break
        rms = math.sqrt(sum(s*s for s in c) / len(c))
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
    out = 'audio_cache/_full.wav'
    with wave.open(lines[0]['audio'], 'r') as w:
        params = w.getparams()
    gap_data = b'\x00' * int(params.framerate * gap * params.sampwidth * params.nchannels)
    with wave.open(out, 'w') as o:
        o.setparams(params)
        for i, l in enumerate(lines):
            with wave.open(l['audio'], 'r') as w:
                o.writeframes(w.readframes(w.getnframes()))
            if i < len(lines) - 1:
                o.writeframes(gap_data)
    return out


def get_ffmpeg():
    """Get ffmpeg path with refreshed PATH."""
    paths = subprocess.run(
        ['powershell', '-Command',
         '[System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True
    ).stdout.strip()
    
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff):
            return ff
    return 'ffmpeg'  # hope it's on PATH


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str)
    parser.add_argument('--test', action='store_true')
    parser.add_argument('--dialogue', type=str)
    args = parser.parse_args()
    
    dialogue = SAMPLE_DIALOGUE
    if args.dialogue:
        with open(args.dialogue) as f:
            dialogue = json.load(f)
    
    print("=== Puppet Stream v2 ===", flush=True)
    
    # 1. Generate TTS + lip sync
    print("\n[1/3] Generating speech...", flush=True)
    lines = []
    for i, d in enumerate(dialogue):
        print(f"  {i+1}/{len(dialogue)}: {d['text'][:50]}...", flush=True)
        audio = synth_tts(d['text'], d['character'])
        if not audio:
            print("    FAILED", flush=True)
            continue
        dur = 0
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
        print(f"    OK {dur:.1f}s", flush=True)
    
    # 2. Render frames to disk
    print("\n[2/3] Rendering frames...", flush=True)
    frame_dir = 'frames'
    if os.path.exists(frame_dir):
        shutil.rmtree(frame_dir)
    os.makedirs(frame_dir)
    
    surface = pygame.Surface((WIDTH, HEIGHT))
    gap_frames = int(FPS * 0.8)
    frame_num = 0
    total_frames = sum(len(l['cues']) for l in lines) + gap_frames * (len(lines) - 1)
    
    t0 = time.time()
    for li, line in enumerate(lines):
        speaker = CHARS[line['char']]['name']
        for f in range(len(line['cues'])):
            mouth = line['cues'][f]
            c1m = mouth if line['char'] == 1 else 'A'
            c2m = mouth if line['char'] == 2 else 'A'
            render_frame(surface, frame_num, c1m, c2m, speaker, line['text'], line['char'])
            pygame.image.save(surface, f"{frame_dir}/frame_{frame_num:06d}.bmp")
            frame_num += 1
        
        # Gap
        if li < len(lines) - 1:
            for f in range(gap_frames):
                render_frame(surface, frame_num, 'A', 'A', '', '', 0)
                pygame.image.save(surface, f"{frame_dir}/frame_{frame_num:06d}.bmp")
                frame_num += 1
        
        elapsed = time.time() - t0
        pct = frame_num / total_frames * 100
        print(f"  {frame_num}/{total_frames} frames ({pct:.0f}%) - {elapsed:.1f}s", flush=True)
    
    print(f"  Done! {frame_num} frames in {time.time()-t0:.1f}s", flush=True)
    
    # 3. Combine with ffmpeg
    print("\n[3/3] Encoding video...", flush=True)
    full_audio = concat_audio(lines)
    ffmpeg = get_ffmpeg()
    
    if args.test or not args.rtmp:
        out_file = 'test_output.mp4'
        cmd = [
            ffmpeg, '-y',
            '-framerate', str(FPS),
            '-i', f'{frame_dir}/frame_%06d.bmp',
            '-i', full_audio,
            '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k',
            '-shortest',
            out_file
        ]
        print(f"  Encoding to {out_file}...", flush=True)
    else:
        cmd = [
            ffmpeg, '-y',
            '-framerate', str(FPS),
            '-i', f'{frame_dir}/frame_%06d.bmp',
            '-i', full_audio,
            '-c:v', 'libx264', '-preset', 'veryfast',
            '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k',
            '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k',
            '-g', str(FPS * 2),
            '-f', 'flv',
            '-shortest',
            args.rtmp
        ]
        print(f"  Streaming to RTMP...", flush=True)
    
    result = subprocess.run(cmd, capture_output=True, timeout=300)
    if result.returncode == 0:
        if args.test or not args.rtmp:
            size = os.path.getsize(out_file) / (1024*1024)
            print(f"\n  SUCCESS! {out_file} ({size:.1f} MB)", flush=True)
        else:
            print(f"\n  Stream complete!", flush=True)
    else:
        print(f"\n  ffmpeg error (code {result.returncode}):", flush=True)
        for line in result.stderr.decode(errors='replace').split('\n')[-10:]:
            if line.strip():
                print(f"    {line.strip()}", flush=True)
    
    # Cleanup frames
    print("  Cleaning up frames...", flush=True)
    shutil.rmtree(frame_dir, ignore_errors=True)
    print("Done!", flush=True)


if __name__ == '__main__':
    main()
