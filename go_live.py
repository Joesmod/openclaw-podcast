"""
Go Live! - Fast episode-based streaming. 
Renders one episode MP4 at a time (takes ~10s), streams it (~90s), 
renders the next one during streaming. Continuous stream, minimal gaps.
"""
import os, sys, time, math, hashlib, wave, struct, subprocess, shutil, threading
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

MOUTH_DEFS = {
    'A': {'w': 20, 'h': 3, 'open': False}, 'B': {'w': 22, 'h': 8, 'open': True},
    'C': {'w': 28, 'h': 14, 'open': True}, 'D': {'w': 30, 'h': 20, 'open': True},
    'E': {'w': 18, 'h': 14, 'open': True}, 'F': {'w': 14, 'h': 12, 'open': True},
}
CHARS = {
    1: {'body': (70,130,230), 'skin': (255,220,185), 'eye': (40,40,40), 'name': 'Blue'},
    2: {'body': (230,70,70), 'skin': (240,200,170), 'eye': (40,40,40), 'name': 'Red'},
}

def draw_char(s, cx, cy, c, mouth, facing='right'):
    pygame.draw.rect(s, c['body'], pygame.Rect(cx-50, cy-130, 100, 130), border_radius=15)
    hy = cy - 190
    pygame.draw.circle(s, c['skin'], (cx, hy), 55)
    dx = 2 if facing == 'right' else -2
    for ex in [-18, 18]:
        pygame.draw.circle(s, (255,255,255), (cx+ex, hy-10), 12)
        pygame.draw.circle(s, c['eye'], (cx+ex+dx, hy-10), 6)
        pygame.draw.circle(s, (255,255,255), (cx+ex+2, hy-12), 3)
    md = MOUTH_DEFS.get(mouth, MOUTH_DEFS['A'])
    my = hy + 20
    if md['open']:
        mr = pygame.Rect(cx-md['w']//2, my-md['h']//2, md['w'], md['h'])
        pygame.draw.ellipse(s, (180,50,50), mr)
        inner = mr.inflate(-4,-4)
        if inner.width > 0 and inner.height > 0: pygame.draw.ellipse(s, (100,20,20), inner)
    else:
        pygame.draw.line(s, (150,60,60), (cx-md['w']//2, my), (cx+md['w']//2, my), 3)

char_sprites = {}
for cid in [1,2]:
    for m in MOUTH_DEFS:
        for f in ['right','left']:
            spr = pygame.Surface((200,300), pygame.SRCALPHA)
            draw_char(spr, 100, 290, CHARS[cid], m, f)
            char_sprites[(cid,m,f)] = spr

BG = pygame.Surface((WIDTH, HEIGHT))
BG.fill((30,30,50))
pygame.draw.rect(BG, (50,50,70), (0, HEIGHT-100, WIDTH, 100))
pygame.draw.line(BG, (80,80,100), (0, HEIGHT-100), (WIDTH, HEIGHT-100), 2)

title_font = pygame.font.SysFont('segoeui', 18)
title_surf = title_font.render("Puppet Stream", True, (120,120,150))
sub_font = pygame.font.SysFont('segoeui', 24, bold=True)
sub_cache = {}
surface = pygame.Surface((WIDTH, HEIGHT))

def get_sub(speaker, text):
    k = (speaker, text)
    if k not in sub_cache:
        bar = pygame.Surface((WIDTH, 60), pygame.SRCALPHA)
        bar.fill((0,0,0,180))
        x = 20
        if speaker:
            ns = sub_font.render(f"{speaker}: ", True, (255,220,100))
            bar.blit(ns, (x, 8)); x += ns.get_width()
        bar.blit(sub_font.render(text, True, (255,255,255)), (x, 8))
        sub_cache[k] = bar
    return sub_cache[k]

def render_frame(fnum, c1m, c2m, speaker, text, talking):
    surface.blit(BG, (0,0))
    bob1 = int(3*abs(math.sin(fnum*0.15))) if talking==1 else 0
    bob2 = int(3*abs(math.sin(fnum*0.15))) if talking==2 else 0
    s1 = char_sprites[(1, c1m, 'right')]
    s2 = char_sprites[(2, c2m, 'left')]
    surface.blit(s1, s1.get_rect(centerx=WIDTH//4, bottom=HEIGHT-100-bob1))
    surface.blit(s2, s2.get_rect(centerx=3*WIDTH//4, bottom=HEIGHT-100-bob2))
    surface.blit(title_surf, (10,10))
    if text: surface.blit(get_sub(speaker, text), (0, HEIGHT-80))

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
$s.SelectVoice($v[{cid-1} % $v.Count].VoiceInfo.Name)
$s.Rate = {'-1' if cid==2 else '0'}
$s.SetOutputToWaveFile("{p.replace(os.sep, '/')}")
$s.Speak("{safe}")
$s.Dispose()
'''
    subprocess.run(['powershell', '-Command', ps], capture_output=True, timeout=30)
    return p if os.path.exists(p) else None

def volume_lipsync(wav_path):
    with wave.open(wav_path, 'r') as w:
        nf=w.getnframes(); fr=w.getframerate(); nc=w.getnchannels(); sw=w.getsampwidth()
        raw=w.readframes(nf)
    samples = struct.unpack(f'<{nf*nc}h', raw) if sw==2 else [s-128 for s in raw]
    if nc==2: samples=samples[::2]
    chunk=max(1,int(fr/FPS)); cues=[]
    for i in range(0, len(samples), chunk):
        c=samples[i:i+chunk]
        if not c: break
        rms=math.sqrt(sum(s*s for s in c)/len(c)); n=min(rms/8000.0, 1.0)
        if n<0.02: m='A'
        elif n<0.08: m='B'
        elif n<0.2: m='C'
        elif n<0.4: m='D'
        elif n<0.6: m='E'
        else: m='F'
        cues.append(m)
    return cues

def get_ffmpeg():
    paths = subprocess.run(['powershell','-Command',
        '[System.Environment]::GetEnvironmentVariable("Path","Machine")+";"+[System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True).stdout.strip()
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff): return ff
    return 'ffmpeg'

FFMPEG = get_ffmpeg()

def render_episode_mp4(output_mp4):
    """Generate a scene, render TTS + frames, encode MP4. Returns duration."""
    dialogue = generate_scene()
    lines = []
    for d in dialogue:
        audio = synth_tts(d['text'], d['character'])
        if not audio: continue
        with wave.open(audio,'r') as w: dur = w.getnframes()/float(w.getframerate())
        cues = volume_lipsync(audio)
        lines.append({'char':d['character'],'text':d['text'],'audio':audio,'duration':dur,'cues':cues})
    if not lines: return 0

    # Concat audio
    with wave.open(lines[0]['audio'],'r') as w: params=w.getparams()
    gap_data = b'\x00'*int(params.framerate*0.8*params.sampwidth*params.nchannels)
    wav_path = output_mp4.replace('.mp4','.wav')
    with wave.open(wav_path,'w') as o:
        o.setparams(params)
        for i,l in enumerate(lines):
            with wave.open(l['audio'],'r') as w: o.writeframes(w.readframes(w.getnframes()))
            if i<len(lines)-1: o.writeframes(gap_data)

    # Render frames
    fd = output_mp4.replace('.mp4','_f')
    os.makedirs(fd, exist_ok=True)
    gap_frames=int(FPS*0.8); fnum=0
    for li,line in enumerate(lines):
        speaker=CHARS[line['char']]['name']
        for f in range(len(line['cues'])):
            mouth=line['cues'][f]
            c1m=mouth if line['char']==1 else 'A'
            c2m=mouth if line['char']==2 else 'A'
            render_frame(fnum, c1m, c2m, speaker, line['text'], line['char'])
            pygame.image.save(surface, f"{fd}/f_{fnum:06d}.bmp")
            fnum+=1
        if li<len(lines)-1:
            for f in range(gap_frames):
                render_frame(fnum,'A','A','','',0)
                pygame.image.save(surface, f"{fd}/f_{fnum:06d}.bmp")
                fnum+=1

    # Encode
    subprocess.run([FFMPEG,'-y','-framerate',str(FPS),'-i',f'{fd}/f_%06d.bmp','-i',wav_path,
        '-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',
        '-shortest',output_mp4], capture_output=True, timeout=300)
    shutil.rmtree(fd, ignore_errors=True)
    try: os.remove(wav_path)
    except: pass
    
    return sum(l['duration'] for l in lines) + 0.8*(len(lines)-1)

def stream_mp4(mp4_path, rtmp_url):
    """Stream a single MP4 at real-time speed. Returns when done."""
    cmd = [FFMPEG,'-y','-re','-i',mp4_path,
        '-c:v','libx264','-preset','ultrafast','-b:v','2500k','-maxrate','2500k',
        '-bufsize','5000k','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',
        '-g',str(FPS*2),'-f','flv',rtmp_url]
    return subprocess.run(cmd, capture_output=True, timeout=600)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    args = parser.parse_args()

    print("=== GO LIVE! ===", flush=True)
    
    episode = 0
    next_mp4 = [None]
    next_dur = [0]
    rendering = threading.Event()
    
    def bg_render():
        """Background: always have next episode ready."""
        while True:
            rendering.wait()
            rendering.clear()
            nonlocal episode
            episode += 1
            path = f"episodes/ep_next_{episode%2}.mp4"
            os.makedirs('episodes', exist_ok=True)
            t0 = time.time()
            dur = render_episode_mp4(path)
            elapsed = time.time()-t0
            next_mp4[0] = path
            next_dur[0] = dur
            print(f"  [BG] Episode ready: {dur:.0f}s content, rendered in {elapsed:.0f}s", flush=True)
    
    bg = threading.Thread(target=bg_render, daemon=True)
    bg.start()
    
    # Render first episode inline
    print("Rendering first episode...", flush=True)
    episode = 1
    first_mp4 = "episodes/ep_first.mp4"
    os.makedirs('episodes', exist_ok=True)
    t0 = time.time()
    dur = render_episode_mp4(first_mp4)
    print(f"First episode: {dur:.0f}s content, rendered in {time.time()-t0:.0f}s", flush=True)
    
    # Start background render of next episode
    rendering.set()
    
    # Stream first episode
    current_mp4 = first_mp4
    stream_count = 0
    
    print("\nSTREAMING!\n", flush=True)
    
    try:
        while True:
            stream_count += 1
            print(f">>> Streaming episode {stream_count}...", flush=True)
            
            result = stream_mp4(current_mp4, args.rtmp)
            
            # Clean up
            try: os.remove(current_mp4)
            except: pass
            
            # Switch to next episode
            if next_mp4[0] and os.path.exists(next_mp4[0]):
                current_mp4 = next_mp4[0]
                next_mp4[0] = None
                rendering.set()  # Start rendering next one
                print(f"  Switching to next episode", flush=True)
            else:
                # Next episode not ready, render inline
                print(f"  Next episode not ready, rendering...", flush=True)
                episode += 1
                current_mp4 = f"episodes/ep_inline_{episode}.mp4"
                dur = render_episode_mp4(current_mp4)
                rendering.set()
    
    except KeyboardInterrupt:
        print("\nStream stopped.", flush=True)


if __name__ == '__main__':
    main()
