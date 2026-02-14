"""
Go Live v2 - Improved visuals with camera shots, better stage, file-based sprites.
"""
import os, sys, time, math, hashlib, wave, struct, subprocess, shutil, threading, random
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
from story_engine import generate_story_episode
from news_scenes import generate_news_scene

WIDTH, HEIGHT = 1280, 720
FPS = 30

MOUTH_SHAPES = ['A', 'B', 'C', 'D', 'E', 'F']
CHARS = {
    1: {'name': 'Blue', 'dir': 'sprites/char1', 'facing': 'right'},
    2: {'name': 'Red', 'dir': 'sprites/char2', 'facing': 'left'},
}

# Camera shot types
SHOT_WIDE = 'wide'           # Both characters visible
SHOT_CLOSE_LEFT = 'close_l'  # Close-up on left character (Blue)
SHOT_CLOSE_RIGHT = 'close_r' # Close-up on right character (Red)
SHOT_OTS_LEFT = 'ots_l'      # Over-the-shoulder from Blue's side
SHOT_OTS_RIGHT = 'ots_r'     # Over-the-shoulder from Red's side

# Load sprites from files
print("Loading sprites...", flush=True)
char_sprites = {}
for cid in [1, 2]:
    d = CHARS[cid]['dir']
    for m in MOUTH_SHAPES:
        path = f"{d}/mouth_{m}.png"
        if os.path.exists(path):
            spr = pygame.image.load(path)
            char_sprites[(cid, m, 'right')] = spr
            char_sprites[(cid, m, 'left')] = pygame.transform.flip(spr, True, False)
        else:
            # Fallback: colored rectangle
            spr = pygame.Surface((200, 300), pygame.SRCALPHA)
            spr.fill((70, 130, 230, 200) if cid == 1 else (230, 70, 70, 200))
            char_sprites[(cid, m, 'right')] = spr
            char_sprites[(cid, m, 'left')] = spr

# Pre-render backgrounds for different shots
def make_stage_bg():
    """Rich stage background."""
    bg = pygame.Surface((WIDTH, HEIGHT))
    # Gradient sky
    for y in range(HEIGHT - 100):
        t = y / (HEIGHT - 100)
        r = int(20 + 15 * t)
        g = int(20 + 15 * t)
        b = int(45 + 20 * t)
        pygame.draw.line(bg, (r, g, b), (0, y), (WIDTH, y))
    
    # Stage curtains (left and right)
    curtain_color = (120, 20, 30)
    curtain_dark = (80, 15, 20)
    # Left curtain
    for x in range(80):
        t = x / 80
        shade = int(120 - 40 * t)
        c = (shade, int(shade * 0.17), int(shade * 0.25))
        pygame.draw.line(bg, c, (x, 0), (x, HEIGHT - 100))
    # Right curtain
    for x in range(80):
        t = x / 80
        shade = int(80 + 40 * t)
        c = (shade, int(shade * 0.17), int(shade * 0.25))
        pygame.draw.line(bg, c, (WIDTH - 80 + x, 0), (WIDTH - 80 + x, HEIGHT - 100))
    # Top curtain valance
    pygame.draw.rect(bg, curtain_color, (0, 0, WIDTH, 35))
    pygame.draw.rect(bg, curtain_dark, (0, 30, WIDTH, 8))
    # Scalloped edge
    for x in range(0, WIDTH, 40):
        pygame.draw.circle(bg, curtain_color, (x + 20, 38), 15)
    
    # Stage floor with perspective
    floor_top = HEIGHT - 100
    for y in range(floor_top, HEIGHT):
        t = (y - floor_top) / 100
        r = int(60 + 30 * t)
        g = int(45 + 20 * t)
        b = int(30 + 10 * t)
        pygame.draw.line(bg, (r, g, b), (0, y), (WIDTH, y))
    
    # Floor highlight line
    pygame.draw.line(bg, (100, 80, 60), (80, floor_top), (WIDTH - 80, floor_top), 2)
    
    # Stage lights (spotlights from top)
    light_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    # Left spotlight
    for r in range(200, 0, -1):
        alpha = max(0, int(8 * (1 - r / 200)))
        pygame.draw.circle(light_surf, (255, 240, 200, alpha), (WIDTH // 4, 50), r)
    # Right spotlight
    for r in range(200, 0, -1):
        alpha = max(0, int(8 * (1 - r / 200)))
        pygame.draw.circle(light_surf, (255, 240, 200, alpha), (3 * WIDTH // 4, 50), r)
    bg.blit(light_surf, (0, 0))
    
    return bg

BG = make_stage_bg()

# Fonts
title_font = pygame.font.SysFont('segoeui', 20, bold=True)
sub_font = pygame.font.SysFont('segoeui', 26, bold=True)
sub_font_sm = pygame.font.SysFont('segoeui', 20)
ep_font = pygame.font.SysFont('segoeui', 14)

# Title bar
title_bar = pygame.Surface((WIDTH, 40), pygame.SRCALPHA)
title_bar.fill((0, 0, 0, 120))
title_text = title_font.render("PUPPET STREAM  LIVE", True, (255, 80, 80))
title_bar.blit(title_text, (WIDTH // 2 - title_text.get_width() // 2, 8))
# Live dot
pygame.draw.circle(title_bar, (255, 50, 50), (WIDTH // 2 + title_text.get_width() // 2 + 15, 18), 5)

sub_cache = {}
surface = pygame.Surface((WIDTH, HEIGHT))


def get_sub(speaker, text):
    k = (speaker, text)
    if k not in sub_cache:
        bar = pygame.Surface((WIDTH, 70), pygame.SRCALPHA)
        # Gradient bar
        for y in range(70):
            alpha = int(200 * (1 - abs(y - 35) / 50))
            pygame.draw.line(bar, (0, 0, 0, max(0, alpha)), (0, y), (WIDTH, y))
        x = 30
        if speaker:
            # Speaker name with colored background pill
            name_surf = sub_font.render(speaker, True, (255, 255, 255))
            pill_w = name_surf.get_width() + 20
            pill = pygame.Surface((pill_w, 32), pygame.SRCALPHA)
            pygame.draw.rect(pill, (255, 80, 80, 200), (0, 0, pill_w, 32), border_radius=16)
            bar.blit(pill, (x, 19))
            bar.blit(name_surf, (x + 10, 20))
            x += pill_w + 12
        text_surf = sub_font_sm.render(text, True, (255, 255, 255))
        bar.blit(text_surf, (x, 24))
        sub_cache[k] = bar
    return sub_cache[k]


def pick_camera_shot(talking_char, line_idx, total_lines):
    """Pick a camera shot based on who's talking and pacing."""
    if line_idx == 0 or line_idx == total_lines - 1:
        return SHOT_WIDE  # Open and close wide
    
    r = random.random()
    if talking_char == 1:
        if r < 0.35: return SHOT_CLOSE_LEFT
        elif r < 0.55: return SHOT_OTS_RIGHT  # Over Red's shoulder at Blue
        else: return SHOT_WIDE
    else:
        if r < 0.35: return SHOT_CLOSE_RIGHT
        elif r < 0.55: return SHOT_OTS_LEFT
        else: return SHOT_WIDE


def render_frame(fnum, c1m, c2m, speaker, text, talking, shot=SHOT_WIDE):
    surface.blit(BG, (0, 0))
    
    bob1 = int(4 * abs(math.sin(fnum * 0.12))) if talking == 1 else 0
    bob2 = int(4 * abs(math.sin(fnum * 0.12))) if talking == 2 else 0
    
    # Idle sway for non-talking character
    sway1 = int(2 * math.sin(fnum * 0.03)) if talking != 1 else 0
    sway2 = int(2 * math.sin(fnum * 0.03 + 1.5)) if talking != 2 else 0
    
    s1 = char_sprites.get((1, c1m, 'right'), char_sprites.get((1, 'A', 'right')))
    s2 = char_sprites.get((2, c2m, 'left'), char_sprites.get((2, 'A', 'left')))
    
    if shot == SHOT_WIDE:
        # Standard two-shot
        r1 = s1.get_rect(centerx=WIDTH//4 + sway1, bottom=HEIGHT-95-bob1)
        r2 = s2.get_rect(centerx=3*WIDTH//4 + sway2, bottom=HEIGHT-95-bob2)
        surface.blit(s1, r1)
        surface.blit(s2, r2)
    
    elif shot == SHOT_CLOSE_LEFT:
        # Close-up on Blue (scaled up, centered)
        big = pygame.transform.scale(s1, (300, 450))
        r = big.get_rect(centerx=WIDTH//2, bottom=HEIGHT-60-bob1)
        surface.blit(big, r)
    
    elif shot == SHOT_CLOSE_RIGHT:
        # Close-up on Red
        big = pygame.transform.scale(s2, (300, 450))
        r = big.get_rect(centerx=WIDTH//2, bottom=HEIGHT-60-bob2)
        surface.blit(big, r)
    
    elif shot == SHOT_OTS_LEFT:
        # Over Blue's shoulder looking at Red
        # Blue in foreground (blurred/dark, partial)
        small_blue = pygame.transform.scale(s1, (250, 375))
        small_blue.set_alpha(120)
        r1 = small_blue.get_rect(centerx=100, bottom=HEIGHT-40)
        surface.blit(small_blue, r1)
        # Red in focus
        big_red = pygame.transform.scale(s2, (260, 390))
        r2 = big_red.get_rect(centerx=WIDTH*2//3 + sway2, bottom=HEIGHT-70-bob2)
        surface.blit(big_red, r2)
    
    elif shot == SHOT_OTS_RIGHT:
        # Over Red's shoulder looking at Blue
        small_red = pygame.transform.scale(s2, (250, 375))
        small_red.set_alpha(120)
        r2 = small_red.get_rect(centerx=WIDTH-100, bottom=HEIGHT-40)
        surface.blit(small_red, r2)
        big_blue = pygame.transform.scale(s1, (260, 390))
        r1 = big_blue.get_rect(centerx=WIDTH//3 + sway1, bottom=HEIGHT-70-bob1)
        surface.blit(big_blue, r1)
    
    # Title bar at top
    surface.blit(title_bar, (0, 0))
    
    # Subtitle at bottom
    if text:
        surface.blit(get_sub(speaker, text), (0, HEIGHT - 80))


# ============================================================
# TTS + LIP SYNC (same as before)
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
    # Mix: 40% story arc, 35% news commentary, 25% fun scenes
    r = random.random()
    if r < 0.40:
        dialogue = generate_story_episode()
    elif r < 0.75:
        dialogue = generate_news_scene()  # Hard-hitting current topics
    else:
        dialogue = generate_scene()
    lines = []
    for d in dialogue:
        audio = synth_tts(d['text'], d['character'])
        if not audio: continue
        with wave.open(audio,'r') as w: dur = w.getnframes()/float(w.getframerate())
        cues = volume_lipsync(audio)
        lines.append({'char':d['character'],'text':d['text'],'audio':audio,'duration':dur,'cues':cues})
    if not lines: return 0

    with wave.open(lines[0]['audio'],'r') as w: params=w.getparams()
    gap_data = b'\x00'*int(params.framerate*0.8*params.sampwidth*params.nchannels)
    wav_path = output_mp4.replace('.mp4','.wav')
    with wave.open(wav_path,'w') as o:
        o.setparams(params)
        for i,l in enumerate(lines):
            with wave.open(l['audio'],'r') as w: o.writeframes(w.readframes(w.getnframes()))
            if i<len(lines)-1: o.writeframes(gap_data)

    fd = output_mp4.replace('.mp4','_f')
    os.makedirs(fd, exist_ok=True)
    gap_frames=int(FPS*0.8); fnum=0
    total_lines = len(lines)
    
    for li, line in enumerate(lines):
        speaker = CHARS[line['char']]['name']
        shot = pick_camera_shot(line['char'], li, total_lines)
        
        for f in range(len(line['cues'])):
            mouth = line['cues'][f]
            c1m = mouth if line['char']==1 else 'A'
            c2m = mouth if line['char']==2 else 'A'
            render_frame(fnum, c1m, c2m, speaker, line['text'], line['char'], shot)
            pygame.image.save(surface, f"{fd}/f_{fnum:06d}.bmp")
            fnum+=1
        if li<len(lines)-1:
            for f in range(gap_frames):
                render_frame(fnum,'A','A','','',0, SHOT_WIDE)
                pygame.image.save(surface, f"{fd}/f_{fnum:06d}.bmp")
                fnum+=1

    subprocess.run([FFMPEG,'-y','-framerate',str(FPS),'-i',f'{fd}/f_%06d.bmp','-i',wav_path,
        '-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',
        '-shortest',output_mp4], capture_output=True, timeout=300)
    shutil.rmtree(fd, ignore_errors=True)
    try: os.remove(wav_path)
    except: pass
    return sum(l['duration'] for l in lines) + 0.8*(len(lines)-1)

def stream_mp4(mp4_path, rtmp_url):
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

    print("=== GO LIVE v2 - Upgraded Visuals ===", flush=True)
    
    episode = 0
    next_mp4 = [None]
    rendering = threading.Event()
    
    def bg_render():
        while True:
            rendering.wait(); rendering.clear()
            nonlocal episode; episode += 1
            path = f"episodes/ep_next_{episode%2}.mp4"
            os.makedirs('episodes', exist_ok=True)
            t0 = time.time()
            dur = render_episode_mp4(path)
            next_mp4[0] = path
            print(f"  [BG] Episode ready: {dur:.0f}s ({time.time()-t0:.0f}s render)", flush=True)
    
    bg = threading.Thread(target=bg_render, daemon=True)
    bg.start()
    
    print("Rendering first episode...", flush=True)
    episode = 1
    first = "episodes/ep_first.mp4"
    os.makedirs('episodes', exist_ok=True)
    t0 = time.time()
    dur = render_episode_mp4(first)
    print(f"First episode: {dur:.0f}s ({time.time()-t0:.0f}s render)", flush=True)
    
    rendering.set()
    current = first
    count = 0
    
    print("\nSTREAMING!\n", flush=True)
    
    try:
        while True:
            count += 1
            print(f">>> Episode {count}...", flush=True)
            stream_mp4(current, args.rtmp)
            try: os.remove(current)
            except: pass
            
            if next_mp4[0] and os.path.exists(next_mp4[0]):
                current = next_mp4[0]
                next_mp4[0] = None
                rendering.set()
            else:
                print(f"  Rendering inline...", flush=True)
                episode += 1
                current = f"episodes/ep_inline_{episode}.mp4"
                render_episode_mp4(current)
                rendering.set()
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)

if __name__ == '__main__':
    main()
