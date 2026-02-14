"""
Endless Puppet Stream - Generates episodes, renders MP4s, streams continuously.
Produces new content while streaming old content. Never stops.

Usage:
  python endless_stream.py --rtmp "rtmp://x.rtmp.youtube.com/live2/KEY"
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
import threading
from pathlib import Path

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()

from dialogue_gen import generate_episode
from scene_writer import generate_scene

WIDTH, HEIGHT = 1280, 720
FPS = 30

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
# RENDERING (same as stream2.py but in functions)
# ============================================================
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

# Pre-render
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

BG = pygame.Surface((WIDTH, HEIGHT))
BG.fill((30, 30, 50))
pygame.draw.rect(BG, (50, 50, 70), (0, HEIGHT-100, WIDTH, 100))
pygame.draw.line(BG, (80, 80, 100), (0, HEIGHT-100), (WIDTH, HEIGHT-100), 2)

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


def render_frame(surface, fnum, c1m, c2m, speaker, text, talking):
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


# ============================================================
# TTS + LIP SYNC
# ============================================================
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
        if n < 0.02: m = 'A'
        elif n < 0.08: m = 'B'
        elif n < 0.2: m = 'C'
        elif n < 0.4: m = 'D'
        elif n < 0.6: m = 'E'
        else: m = 'F'
        cues.append(m)
    return cues


# ============================================================
# EPISODE RENDERING
# ============================================================
def render_episode(dialogue, output_mp4):
    """Render a dialogue to MP4. Returns duration in seconds."""
    # TTS
    lines = []
    for d in dialogue:
        audio = synth_tts(d['text'], d['character'])
        if not audio: continue
        with wave.open(audio, 'r') as w:
            dur = w.getnframes() / float(w.getframerate())
        cues = volume_lipsync(audio)
        lines.append({'char': d['character'], 'text': d['text'],
                      'audio': audio, 'duration': dur, 'cues': cues})
    
    if not lines: return 0
    
    # Concat audio
    with wave.open(lines[0]['audio'], 'r') as w: params = w.getparams()
    gap_data = b'\x00' * int(params.framerate * 0.8 * params.sampwidth * params.nchannels)
    audio_path = output_mp4.replace('.mp4', '.wav')
    with wave.open(audio_path, 'w') as o:
        o.setparams(params)
        for i, l in enumerate(lines):
            with wave.open(l['audio'], 'r') as w:
                o.writeframes(w.readframes(w.getnframes()))
            if i < len(lines) - 1:
                o.writeframes(gap_data)
    
    # Render frames
    frame_dir = output_mp4.replace('.mp4', '_frames')
    os.makedirs(frame_dir, exist_ok=True)
    surface = pygame.Surface((WIDTH, HEIGHT))
    gap_frames = int(FPS * 0.8)
    fnum = 0
    
    for li, line in enumerate(lines):
        speaker = CHARS[line['char']]['name']
        for f in range(len(line['cues'])):
            mouth = line['cues'][f]
            c1m = mouth if line['char'] == 1 else 'A'
            c2m = mouth if line['char'] == 2 else 'A'
            render_frame(surface, fnum, c1m, c2m, speaker, line['text'], line['char'])
            pygame.image.save(surface, f"{frame_dir}/f_{fnum:06d}.bmp")
            fnum += 1
        if li < len(lines) - 1:
            for f in range(gap_frames):
                render_frame(surface, fnum, 'A', 'A', '', '', 0)
                pygame.image.save(surface, f"{frame_dir}/f_{fnum:06d}.bmp")
                fnum += 1
    
    # Encode
    ffmpeg = get_ffmpeg()
    cmd = [ffmpeg, '-y', '-framerate', str(FPS),
           '-i', f'{frame_dir}/f_%06d.bmp',
           '-i', audio_path,
           '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '128k', '-shortest', output_mp4]
    subprocess.run(cmd, capture_output=True, timeout=300)
    
    # Cleanup
    shutil.rmtree(frame_dir, ignore_errors=True)
    try: os.remove(audio_path)
    except: pass
    
    duration = sum(l['duration'] for l in lines) + 0.8 * (len(lines) - 1)
    return duration


def get_ffmpeg():
    paths = subprocess.run(
        ['powershell', '-Command',
         '[System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True
    ).stdout.strip()
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff): return ff
    return 'ffmpeg'


# ============================================================
# ENDLESS STREAM
# ============================================================
def endless_stream(rtmp_url):
    print("=== ENDLESS PUPPET STREAM ===", flush=True)
    
    os.makedirs('episodes', exist_ok=True)
    ffmpeg = get_ffmpeg()
    episode_num = 0
    
    # Pre-generate first batch
    BATCH_SIZE = 3
    print(f"\nPre-generating {BATCH_SIZE} episodes...", flush=True)
    ready_episodes = []
    
    for i in range(BATCH_SIZE):
        episode_num += 1
        ep_file = f"episodes/ep_{episode_num:04d}.mp4"
        dialogue = generate_scene()  # Uses the rich scene writer
        print(f"  Episode {episode_num}: {len(dialogue)} lines...", flush=True, end='')
        dur = render_episode(dialogue, ep_file)
        print(f" {dur:.0f}s", flush=True)
        ready_episodes.append(ep_file)
    
    print(f"\nStarting endless stream to RTMP...", flush=True)
    
    # Stream loop: play episodes, generate new ones in background
    generating = threading.Event()
    next_episode = [None]
    
    def generate_next():
        """Background thread to generate the next episode."""
        nonlocal episode_num
        while True:
            generating.wait()  # Wait until signaled
            generating.clear()
            episode_num += 1
            ep_file = f"episodes/ep_{episode_num:04d}.mp4"
            dialogue = generate_scene()
            dur = render_episode(dialogue, ep_file)
            next_episode[0] = ep_file
            print(f"  [BG] Episode {episode_num} ready ({dur:.0f}s)", flush=True)
    
    gen_thread = threading.Thread(target=generate_next, daemon=True)
    gen_thread.start()
    
    try:
        while True:
            for ep_file in ready_episodes:
                if not os.path.exists(ep_file):
                    continue
                
                # Start generating next episode while streaming this one
                generating.set()
                
                print(f"\n  STREAMING: {ep_file}", flush=True)
                
                # Stream this episode at real-time speed
                cmd = [
                    ffmpeg, '-y', '-re',
                    '-i', ep_file,
                    '-c:v', 'libx264', '-preset', 'ultrafast',
                    '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k',
                    '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '128k',
                    '-g', str(FPS * 2),
                    '-f', 'flv',
                    rtmp_url
                ]
                
                result = subprocess.run(cmd, capture_output=True, timeout=600)
                if result.returncode != 0:
                    stderr = result.stderr.decode(errors='replace')
                    # Check if it's just PowerShell being dumb about stderr
                    if 'speed=' in stderr:
                        pass  # It worked fine
                    else:
                        print(f"  ffmpeg issue: {stderr[-200:]}", flush=True)
                
                # Clean up old episode
                try: os.remove(ep_file)
                except: pass
            
            # Add any newly generated episode to the queue
            if next_episode[0]:
                ready_episodes = [next_episode[0]]
                next_episode[0] = None
            else:
                # Generate inline if background wasn't ready
                episode_num += 1
                ep_file = f"episodes/ep_{episode_num:04d}.mp4"
                dialogue = generate_scene()
                print(f"  Generating episode {episode_num}...", flush=True)
                dur = render_episode(dialogue, ep_file)
                ready_episodes = [ep_file]
    
    except KeyboardInterrupt:
        print("\nStream stopped.", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    args = parser.parse_args()
    endless_stream(args.rtmp)


if __name__ == '__main__':
    main()
