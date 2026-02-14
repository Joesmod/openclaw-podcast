"""
Go Live v4 - Persistent RTMP connection using named pipe / concat approach.
Keeps one ffmpeg process alive and feeds it episodes via concat file.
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
    1: {'name': 'JRE', 'dir': 'sprites/char1', 'facing': 'right'},
    2: {'name': 'GUEST', 'dir': 'sprites/char2', 'facing': 'left'},
}

SHOT_WIDE = 'wide'
SHOT_CLOSE_LEFT = 'close_l'
SHOT_CLOSE_RIGHT = 'close_r'
SHOT_OTS_LEFT = 'ots_l'
SHOT_OTS_RIGHT = 'ots_r'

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
            spr = pygame.Surface((250, 350), pygame.SRCALPHA)
            spr.fill((70, 70, 80, 200))
            char_sprites[(cid, m, 'right')] = spr
            char_sprites[(cid, m, 'left')] = spr


def make_studio_bg():
    """Dark podcast studio."""
    bg = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(18 + 8 * t); g = int(15 + 6 * t); b = int(22 + 10 * t)
        pygame.draw.line(bg, (r, g, b), (0, y), (WIDTH, y))
    # Brick texture
    for y in range(0, HEIGHT - 200, 40):
        pygame.draw.line(bg, (25, 22, 28), (0, y), (WIDTH, y), 1)
    for x in range(0, WIDTH, 80):
        for y in range(0, HEIGHT - 200, 40):
            offset = 40 if (y // 40) % 2 else 0
            pygame.draw.line(bg, (25, 22, 28), (x + offset, y), (x + offset, y + 40), 1)
    # LED strip
    led_y = 80
    glow = pygame.Surface((WIDTH, 120), pygame.SRCALPHA)
    for r in range(60, 0, -1):
        alpha = max(0, int(4 * (1 - r / 60)))
        pygame.draw.line(glow, (200, 120, 40, alpha), (100, 60 - r), (WIDTH - 100, 60 - r), 1)
        pygame.draw.line(glow, (200, 120, 40, alpha), (100, 60 + r), (WIDTH - 100, 60 + r), 1)
    bg.blit(glow, (0, led_y - 30))
    pygame.draw.line(bg, (220, 150, 50), (100, led_y), (WIDTH - 100, led_y), 2)
    pygame.draw.line(bg, (255, 200, 80), (100, led_y + 1), (WIDTH - 100, led_y + 1), 1)
    # Desk
    desk_y = HEIGHT - 190
    for y in range(desk_y, desk_y + 25):
        t = (y - desk_y) / 25; c = int(50 + 15 * (1 - t))
        pygame.draw.line(bg, (c, int(c * 0.7), int(c * 0.5)), (60, y), (WIDTH - 60, y))
    pygame.draw.line(bg, (80, 60, 40), (60, desk_y), (WIDTH - 60, desk_y), 2)
    pygame.draw.rect(bg, (30, 25, 20), (60, desk_y + 25, WIDTH - 120, 165))
    pygame.draw.rect(bg, (25, 20, 18), (100, desk_y + 25, 8, 165))
    pygame.draw.rect(bg, (25, 20, 18), (WIDTH - 108, desk_y + 25, 8, 165))
    # Desk items
    pygame.draw.rect(bg, (35, 35, 40), (200, desk_y - 30, 18, 30))
    pygame.draw.rect(bg, (45, 45, 50), (200, desk_y - 30, 18, 5))
    pygame.draw.rect(bg, (35, 35, 40), (WIDTH - 220, desk_y - 30, 18, 30))
    pygame.draw.rect(bg, (45, 45, 50), (WIDTH - 220, desk_y - 30, 18, 5))
    pygame.draw.rect(bg, (40, 40, 45), (WIDTH//2 - 40, desk_y - 15, 80, 15))
    pygame.draw.rect(bg, (50, 80, 50), (WIDTH//2 - 38, desk_y - 14, 76, 12))
    # Spotlights
    light = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for r in range(250, 0, -1):
        alpha = max(0, int(5 * (1 - r / 250)))
        pygame.draw.circle(light, (220, 170, 80, alpha), (WIDTH // 4 + 30, 0), r)
    for r in range(250, 0, -1):
        alpha = max(0, int(5 * (1 - r / 250)))
        pygame.draw.circle(light, (220, 170, 80, alpha), (3 * WIDTH // 4 - 30, 0), r)
    for r in range(300, 0, -1):
        alpha = max(0, int(2 * (1 - r / 300)))
        pygame.draw.circle(light, (180, 140, 60, alpha), (WIDTH // 2, 50), r)
    bg.blit(light, (0, 0))
    # Logo
    logo_font = pygame.font.SysFont('impact', 42) if pygame.font.match_font('impact') else pygame.font.SysFont('segoeui', 38, bold=True)
    logo = logo_font.render("PUPPET TALK", True, (180, 130, 50))
    glow_surf = pygame.Surface((logo.get_width() + 40, logo.get_height() + 20), pygame.SRCALPHA)
    glow_surf.fill((200, 150, 50, 15))
    bg.blit(glow_surf, (WIDTH//2 - glow_surf.get_width()//2, 110))
    bg.blit(logo, (WIDTH//2 - logo.get_width()//2, 115))
    return bg, desk_y

BG, DESK_Y = make_studio_bg()
title_font = pygame.font.SysFont('segoeui', 16)
sub_font = pygame.font.SysFont('segoeui', 24, bold=True)
sub_font_sm = pygame.font.SysFont('segoeui', 20)
surface = pygame.Surface((WIDTH, HEIGHT))
sub_cache = {}

def get_sub(speaker, text):
    k = (speaker, text)
    if k not in sub_cache:
        bar = pygame.Surface((WIDTH, 65), pygame.SRCALPHA)
        for y in range(65):
            alpha = int(180 * (1 - abs(y - 32) / 45))
            pygame.draw.line(bar, (10, 10, 15, max(0, alpha)), (0, y), (WIDTH, y))
        x = 25
        if speaker:
            name_surf = sub_font.render(speaker, True, (220, 170, 60))
            bar.blit(name_surf, (x, 18)); x += name_surf.get_width() + 15
            pygame.draw.line(bar, (220, 170, 60, 150), (x - 8, 15), (x - 8, 48), 1)
        text_surf = sub_font_sm.render(text, True, (220, 220, 220))
        bar.blit(text_surf, (x, 21))
        sub_cache[k] = bar
    return sub_cache[k]

def pick_camera_shot(talking_char, line_idx, total_lines):
    if line_idx == 0 or line_idx == total_lines - 1: return SHOT_WIDE
    r = random.random()
    if talking_char == 1:
        if r < 0.4: return SHOT_CLOSE_LEFT
        elif r < 0.6: return SHOT_OTS_RIGHT
        else: return SHOT_WIDE
    else:
        if r < 0.4: return SHOT_CLOSE_RIGHT
        elif r < 0.6: return SHOT_OTS_LEFT
        else: return SHOT_WIDE

def render_frame(fnum, c1m, c2m, speaker, text, talking, shot=SHOT_WIDE):
    surface.blit(BG, (0, 0))
    bob1 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 1 else 0
    bob2 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 2 else 0
    breathe1 = int(2 * math.sin(fnum * 0.04)) if talking != 1 else 0
    breathe2 = int(2 * math.sin(fnum * 0.04 + 1.2)) if talking != 2 else 0
    s1 = char_sprites.get((1, c1m, 'right'), char_sprites.get((1, 'A', 'right')))
    s2 = char_sprites.get((2, c2m, 'left'), char_sprites.get((2, 'A', 'left')))
    char_bottom = DESK_Y + 5
    if shot == SHOT_WIDE:
        surface.blit(s1, s1.get_rect(centerx=WIDTH//4+30, bottom=char_bottom-bob1+breathe1))
        surface.blit(s2, s2.get_rect(centerx=3*WIDTH//4-30, bottom=char_bottom-bob2+breathe2))
    elif shot == SHOT_CLOSE_LEFT:
        big = pygame.transform.scale(s1, (375, 525))
        surface.blit(big, big.get_rect(centerx=WIDTH//2, bottom=char_bottom+130-bob1))
    elif shot == SHOT_CLOSE_RIGHT:
        big = pygame.transform.scale(s2, (375, 525))
        surface.blit(big, big.get_rect(centerx=WIDTH//2, bottom=char_bottom+130-bob2))
    elif shot == SHOT_OTS_LEFT:
        fg = pygame.transform.scale(s1, (300, 420)); fg.set_alpha(100)
        surface.blit(fg, fg.get_rect(centerx=80, bottom=char_bottom+100))
        big = pygame.transform.scale(s2, (320, 450))
        surface.blit(big, big.get_rect(centerx=WIDTH*2//3, bottom=char_bottom+80-bob2))
    elif shot == SHOT_OTS_RIGHT:
        fg = pygame.transform.scale(s2, (300, 420)); fg.set_alpha(100)
        surface.blit(fg, fg.get_rect(centerx=WIDTH-80, bottom=char_bottom+100))
        big = pygame.transform.scale(s1, (320, 450))
        surface.blit(big, big.get_rect(centerx=WIDTH//3, bottom=char_bottom+80-bob1))
    # Desk overlay
    pygame.draw.rect(surface, (30, 25, 20), (60, DESK_Y+25, WIDTH-120, 165))
    for y in range(DESK_Y, DESK_Y+25):
        t=(y-DESK_Y)/25; c=int(50+15*(1-t))
        pygame.draw.line(surface, (c,int(c*0.7),int(c*0.5)), (60,y), (WIDTH-60,y))
    pygame.draw.line(surface, (80,60,40), (60,DESK_Y), (WIDTH-60,DESK_Y), 2)
    pygame.draw.rect(surface, (35,35,40), (200,DESK_Y-30,18,30))
    pygame.draw.rect(surface, (45,45,50), (200,DESK_Y-30,18,5))
    pygame.draw.rect(surface, (35,35,40), (WIDTH-220,DESK_Y-30,18,30))
    pygame.draw.rect(surface, (45,45,50), (WIDTH-220,DESK_Y-30,18,5))
    if (fnum//20)%2==0: pygame.draw.circle(surface, (200,40,40), (WIDTH-40,25), 6)
    rec_text = title_font.render("REC", True, (200,40,40))
    surface.blit(rec_text, (WIDTH-75, 16))
    secs = fnum // FPS
    tc = f"{secs//3600:02d}:{(secs%3600)//60:02d}:{secs%60:02d}"
    surface.blit(title_font.render(tc, True, (120,120,130)), (15,16))
    if text: surface.blit(get_sub(speaker, text), (0, HEIGHT-70))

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
    r = random.random()
    if r < 0.40: dialogue = generate_story_episode()
    elif r < 0.75: dialogue = generate_news_scene()
    else: dialogue = generate_scene()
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
    gap_frames=int(FPS*0.8); fnum=0; total_lines=len(lines)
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


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    args = parser.parse_args()

    print("=== PUPPET TALK v4 - Persistent RTMP ===", flush=True)
    
    # Pre-render first 3 episodes
    eps = []
    for i in range(3):
        path = f"episodes/ep_init_{i}.mp4"
        os.makedirs('episodes', exist_ok=True)
        t0 = time.time()
        dur = render_episode_mp4(path)
        print(f"Pre-rendered episode {i+1}: {dur:.0f}s ({time.time()-t0:.0f}s render)", flush=True)
        eps.append(path)
    
    # Concatenate into one big MP4 to start
    concat_file = "episodes/concat_list.txt"
    
    episode_counter = 3
    
    while True:
        # Write concat file
        with open(concat_file, 'w') as f:
            for ep in eps:
                f.write(f"file '{os.path.abspath(ep)}'\n")
        
        # Concatenate all episodes into one file
        merged = f"episodes/merged_{episode_counter}.mp4"
        subprocess.run([FFMPEG, '-y', '-f', 'concat', '-safe', '0', '-i', concat_file,
            '-c', 'copy', merged], capture_output=True, timeout=120)
        
        print(f"\n>>> Streaming merged block ({len(eps)} episodes)...", flush=True)
        
        # Start background rendering while streaming
        new_eps = []
        render_done = threading.Event()
        
        def bg_render():
            nonlocal episode_counter
            for i in range(3):
                episode_counter += 1
                path = f"episodes/ep_bg_{episode_counter}.mp4"
                t0 = time.time()
                dur = render_episode_mp4(path)
                new_eps.append(path)
                print(f"  [BG] Episode {episode_counter}: {dur:.0f}s ({time.time()-t0:.0f}s)", flush=True)
            render_done.set()
        
        bg = threading.Thread(target=bg_render, daemon=True)
        bg.start()
        
        # Stream the merged file with -re (real-time)
        cmd = [FFMPEG, '-y', '-re', '-i', merged,
            '-c:v', 'libx264', '-preset', 'ultrafast', '-b:v', '2500k',
            '-maxrate', '2500k', '-bufsize', '5000k', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k', '-g', str(FPS*2),
            '-f', 'flv', args.rtmp]
        subprocess.run(cmd, capture_output=True, timeout=1800)
        
        # Clean up old episodes
        for ep in eps:
            try: os.remove(ep)
            except: pass
        try: os.remove(merged)
        except: pass
        
        # Wait for background renders
        render_done.wait(timeout=120)
        
        if new_eps:
            eps = new_eps.copy()
        else:
            # Fallback: render one inline
            episode_counter += 1
            path = f"episodes/ep_fb_{episode_counter}.mp4"
            render_episode_mp4(path)
            eps = [path]


if __name__ == '__main__':
    main()
