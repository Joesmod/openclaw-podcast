"""
Go Live v5 - PyToon character with podcast studio.
Uses pytoon's lazykh character art + professional viseme system.
Two characters (recolored) at a desk, podcast style.
"""
import os, sys, time, math, hashlib, wave, struct, subprocess, shutil, threading, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)

# Import dialogue generators
from scene_writer import generate_scene
from story_engine import generate_story_episode
from news_scenes import generate_news_scene

WIDTH, HEIGHT = 1280, 720
FPS = 30

# PyToon assets
ASSETS = 'pytoon_assets'
POSES = sorted([f for f in os.listdir(f'{ASSETS}/poses') if f.endswith('.png')],
               key=lambda x: int(x.split('.')[0]))
VISEMES_POS = sorted([f for f in os.listdir(f'{ASSETS}/visemes/positive') if f.endswith('.png')],
                     key=lambda x: int(x.split('.')[0]))
VISEMES_NEG = sorted([f for f in os.listdir(f'{ASSETS}/visemes/negative') if f.endswith('.png')],
                     key=lambda x: int(x.split('.')[0]))

print(f"Loaded {len(POSES)} poses, {len(VISEMES_POS)} positive visemes, {len(VISEMES_NEG)} negative visemes", flush=True)

# Map our mouth shapes (A-F) to viseme indices
# A=closed, B=slight, C=medium, D=wide, E=wide-thin, F=tight
MOUTH_TO_VISEME = {
    'A': 1,   # closed
    'B': 3,   # slight open
    'C': 5,   # medium
    'D': 8,   # wide open
    'E': 7,   # wide thin
    'F': 2,   # tight
}

# Load and prepare character images
print("Preparing characters...", flush=True)

def load_pose(idx):
    """Load a pose image."""
    fname = f"{idx}.png"
    if fname in POSES:
        return Image.open(f'{ASSETS}/poses/{fname}').convert('RGBA')
    return Image.open(f'{ASSETS}/poses/{POSES[0]}').convert('RGBA')

def load_viseme(idx, positive=True):
    """Load a viseme (mouth) image."""
    folder = 'positive' if positive else 'negative'
    files = VISEMES_POS if positive else VISEMES_NEG
    fname = f"{idx}.png"
    if fname in files:
        return Image.open(f'{ASSETS}/visemes/{folder}/{fname}').convert('RGBA')
    return Image.open(f'{ASSETS}/visemes/{folder}/{files[0]}').convert('RGBA')

def recolor_character(img, hue_shift):
    """Shift the hue of a character image using vectorized numpy ops."""
    arr = np.array(img).astype(np.float32)
    rgb = arr[:, :, :3] / 255.0
    alpha = arr[:, :, 3]
    mask = alpha > 50
    
    # RGB to HSV vectorized
    from matplotlib.colors import rgb_to_hsv, hsv_to_rgb
    hsv = rgb_to_hsv(rgb)
    hsv[:, :, 0] = (hsv[:, :, 0] + hue_shift) % 1.0
    # Only apply to non-transparent pixels
    new_rgb = hsv_to_rgb(hsv)
    
    result = np.zeros_like(arr)
    result[:, :, :3] = np.where(mask[:, :, None], new_rgb * 255, arr[:, :, :3])
    result[:, :, 3] = alpha
    return Image.fromarray(result.astype(np.uint8))

# Pre-load character poses (use different poses for each character)
CHAR1_POSE_IDX = 5   # confident pose
CHAR2_POSE_IDX = 15  # different pose

char1_base = load_pose(CHAR1_POSE_IDX)
char2_base_raw = load_pose(CHAR2_POSE_IDX)

# Recolor char2 to blue-ish (shift hue from yellow)
print("Recoloring character 2 (this may take a moment)...", flush=True)
char2_base = recolor_character(char2_base_raw, 0.55)  # Shift to blue/teal

# Scale characters for the frame
CHAR_HEIGHT = 420
def scale_char(img):
    ratio = CHAR_HEIGHT / img.height
    return img.resize((int(img.width * ratio), CHAR_HEIGHT), Image.LANCZOS)

char1_base = scale_char(char1_base)
char2_base = scale_char(char2_base)
# Flip char2 to face left
char2_base = char2_base.transpose(Image.FLIP_LEFT_RIGHT)

# Pre-load all visemes scaled
viseme_cache = {}
def get_viseme(mouth_shape, positive=True, flipped=False):
    key = (mouth_shape, positive, flipped)
    if key not in viseme_cache:
        idx = MOUTH_TO_VISEME.get(mouth_shape, 1)
        vis = load_viseme(idx, positive)
        # Scale viseme to match character head size
        vis = vis.resize((int(vis.width * 0.6), int(vis.height * 0.6)), Image.LANCZOS)
        if flipped:
            vis = vis.transpose(Image.FLIP_LEFT_RIGHT)
        viseme_cache[key] = vis
    return viseme_cache[key]

# Pre-build studio background with PIL
print("Building studio background...", flush=True)

def make_studio():
    bg = Image.new('RGB', (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(bg)
    
    # Dark gradient wall
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(20 + 10 * t)
        g = int(18 + 8 * t)
        b = int(28 + 12 * t)
        draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))
    
    # Brick texture
    for y in range(0, HEIGHT - 180, 38):
        draw.line([(0, y), (WIDTH, y)], fill=(28, 25, 32), width=1)
    for x in range(0, WIDTH, 76):
        for y in range(0, HEIGHT - 180, 38):
            offset = 38 if (y // 38) % 2 else 0
            draw.line([(x + offset, y), (x + offset, y + 38)], fill=(28, 25, 32), width=1)
    
    # LED strip accent
    led_y = 75
    draw.line([(100, led_y), (WIDTH - 100, led_y)], fill=(220, 150, 50), width=3)
    
    # Warm glow around LED
    glow = Image.new('RGBA', (WIDTH, 80), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    for r in range(40, 0, -1):
        alpha = max(0, int(6 * (1 - r / 40)))
        glow_draw.line([(100, 40 - r), (WIDTH - 100, 40 - r)], fill=(200, 130, 50, alpha))
        glow_draw.line([(100, 40 + r), (WIDTH - 100, 40 + r)], fill=(200, 130, 50, alpha))
    bg.paste(Image.alpha_composite(Image.new('RGBA', glow.size, (0,0,0,0)), glow).convert('RGB'),
             (0, led_y - 40), mask=glow.split()[3])
    
    # Show logo
    try:
        font_large = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 44)
    except:
        font_large = ImageFont.load_default()
    draw.text((WIDTH//2, 110), "PUPPET TALK", fill=(180, 130, 50), font=font_large, anchor='mt')
    
    # Desk
    desk_y = HEIGHT - 185
    for y in range(desk_y, desk_y + 22):
        t = (y - desk_y) / 22
        c = int(55 + 15 * (1 - t))
        draw.line([(60, y), (WIDTH - 60, y)], fill=(c, int(c*0.7), int(c*0.5)))
    draw.line([(60, desk_y), (WIDTH - 60, desk_y)], fill=(85, 65, 45), width=2)
    # Desk front
    draw.rectangle([(60, desk_y + 22), (WIDTH - 60, HEIGHT)], fill=(32, 27, 22))
    
    # Water bottles
    draw.rectangle([(200, desk_y - 28), (216, desk_y)], fill=(38, 38, 42))
    draw.rectangle([(WIDTH - 218, desk_y - 28), (WIDTH - 202, desk_y)], fill=(38, 38, 42))
    
    return bg, desk_y

BG_PIL, DESK_Y = make_studio()

# Spotlight overlay (RGBA)
spotlight = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
sp_draw = ImageDraw.Draw(spotlight)
for r in range(200, 0, -1):
    alpha = max(0, int(4 * (1 - r / 200)))
    sp_draw.ellipse([(WIDTH//4+30-r, -r), (WIDTH//4+30+r, r)], fill=(220, 180, 90, alpha))
    sp_draw.ellipse([(3*WIDTH//4-30-r, -r), (3*WIDTH//4-30+r, r)], fill=(220, 180, 90, alpha))

print("Studio ready!", flush=True)

# Fonts
try:
    sub_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
    sub_font_bold = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 24)
    small_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
except:
    sub_font = ImageFont.load_default()
    sub_font_bold = sub_font
    small_font = sub_font

CHARS = {1: 'HOST', 2: 'GUEST'}

SHOT_WIDE = 'wide'
SHOT_CLOSE_LEFT = 'close_l'
SHOT_CLOSE_RIGHT = 'close_r'

def pick_camera_shot(talking_char, line_idx, total_lines):
    if line_idx == 0 or line_idx == total_lines - 1: return SHOT_WIDE
    r = random.random()
    if talking_char == 1:
        if r < 0.4: return SHOT_CLOSE_LEFT
        else: return SHOT_WIDE
    else:
        if r < 0.4: return SHOT_CLOSE_RIGHT
        else: return SHOT_WIDE


def render_frame_pil(fnum, c1_mouth, c2_mouth, speaker, text, talking, shot=SHOT_WIDE):
    """Render a frame using PIL with pytoon characters."""
    frame = BG_PIL.copy()
    
    # Compose characters
    bob1 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 1 else 0
    bob2 = int(3 * abs(math.sin(fnum * 0.15))) if talking == 2 else 0
    
    char_bottom = DESK_Y - 5
    
    # Get mouth overlays
    vis1 = get_viseme(c1_mouth, positive=True, flipped=False)
    vis2 = get_viseme(c2_mouth, positive=True, flipped=True)
    
    if shot == SHOT_WIDE:
        # Char 1 (left)
        c1x = WIDTH // 4 + 30 - char1_base.width // 2
        c1y = char_bottom - char1_base.height - bob1
        frame.paste(char1_base, (c1x, c1y), char1_base)
        # Mouth on char1 (approximate head center)
        m1x = c1x + char1_base.width // 2 - vis1.width // 2
        m1y = c1y + 95 - bob1  # Head is at top of sprite
        frame.paste(vis1, (m1x, m1y), vis1)
        
        # Char 2 (right)
        c2x = 3 * WIDTH // 4 - 30 - char2_base.width // 2
        c2y = char_bottom - char2_base.height - bob2
        frame.paste(char2_base, (c2x, c2y), char2_base)
        m2x = c2x + char2_base.width // 2 - vis2.width // 2
        m2y = c2y + 95 - bob2
        frame.paste(vis2, (m2x, m2y), vis2)
        
    elif shot == SHOT_CLOSE_LEFT:
        # Zoomed char1
        big = char1_base.resize((int(char1_base.width * 1.5), int(char1_base.height * 1.5)), Image.LANCZOS)
        bx = WIDTH // 2 - big.width // 2
        by = char_bottom + 80 - big.height - bob1
        frame.paste(big, (bx, by), big)
        vis_big = vis1.resize((int(vis1.width * 1.5), int(vis1.height * 1.5)), Image.LANCZOS)
        frame.paste(vis_big, (bx + big.width//2 - vis_big.width//2, by + 140 - bob1), vis_big)
        
    elif shot == SHOT_CLOSE_RIGHT:
        big = char2_base.resize((int(char2_base.width * 1.5), int(char2_base.height * 1.5)), Image.LANCZOS)
        bx = WIDTH // 2 - big.width // 2
        by = char_bottom + 80 - big.height - bob2
        frame.paste(big, (bx, by), big)
        vis_big = vis2.resize((int(vis2.width * 1.5), int(vis2.height * 1.5)), Image.LANCZOS)
        frame.paste(vis_big, (bx + big.width//2 - vis_big.width//2, by + 140 - bob2), vis_big)
    
    # Apply spotlight overlay
    frame = Image.alpha_composite(frame.convert('RGBA'), spotlight).convert('RGB')
    
    # Re-draw desk front (over character feet)
    draw = ImageDraw.Draw(frame)
    draw.rectangle([(60, DESK_Y + 22), (WIDTH - 60, HEIGHT)], fill=(32, 27, 22))
    for y in range(DESK_Y, DESK_Y + 22):
        t = (y - DESK_Y) / 22
        c = int(55 + 15 * (1 - t))
        draw.line([(60, y), (WIDTH - 60, y)], fill=(c, int(c*0.7), int(c*0.5)))
    draw.line([(60, DESK_Y), (WIDTH - 60, DESK_Y)], fill=(85, 65, 45), width=2)
    
    # REC indicator
    if (fnum // 20) % 2 == 0:
        draw.ellipse([(WIDTH-46, 19), (WIDTH-34, 31)], fill=(200, 40, 40))
    draw.text((WIDTH - 75, 17), "REC", fill=(200, 40, 40), font=small_font)
    
    # Timecode
    secs = fnum // FPS
    tc = f"{secs//3600:02d}:{(secs%3600)//60:02d}:{secs%60:02d}"
    draw.text((15, 17), tc, fill=(120, 120, 130), font=small_font)
    
    # Subtitle bar
    if text:
        # Semi-transparent bar
        sub_bar = Image.new('RGBA', (WIDTH, 60), (10, 10, 15, 170))
        frame_rgba = frame.convert('RGBA')
        frame_rgba.paste(Image.alpha_composite(
            Image.new('RGBA', (WIDTH, 60), (0,0,0,0)), sub_bar),
            (0, HEIGHT - 65))
        frame = frame_rgba.convert('RGB')
        draw = ImageDraw.Draw(frame)
        x = 25
        if speaker:
            draw.text((x, HEIGHT - 52), speaker, fill=(220, 170, 60), font=sub_font_bold)
            bbox = draw.textbbox((x, HEIGHT - 52), speaker, font=sub_font_bold)
            x = bbox[2] + 15
            draw.line([(x - 8, HEIGHT - 55), (x - 8, HEIGHT - 20)], fill=(220, 170, 60), width=1)
        draw.text((x, HEIGHT - 50), text, fill=(220, 220, 220), font=sub_font)
    
    return frame


# ============================================================
# TTS + LIP SYNC (unchanged)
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
        speaker = CHARS[line['char']]
        shot = pick_camera_shot(line['char'], li, total_lines)
        for f in range(len(line['cues'])):
            mouth = line['cues'][f]
            c1m = mouth if line['char']==1 else 'A'
            c2m = mouth if line['char']==2 else 'A'
            frame = render_frame_pil(fnum, c1m, c2m, speaker, line['text'], line['char'], shot)
            frame.save(f"{fd}/f_{fnum:06d}.bmp")
            fnum+=1
        if li<len(lines)-1:
            for f in range(gap_frames):
                frame = render_frame_pil(fnum,'A','A','','',0, SHOT_WIDE)
                frame.save(f"{fd}/f_{fnum:06d}.bmp")
                fnum+=1
    
    subprocess.run([FFMPEG,'-y','-framerate',str(FPS),'-i',f'{fd}/f_%06d.bmp','-i',wav_path,
        '-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',
        '-shortest',output_mp4], capture_output=True, timeout=600)
    shutil.rmtree(fd, ignore_errors=True)
    try: os.remove(wav_path)
    except: pass
    return sum(l['duration'] for l in lines) + 0.8*(len(lines)-1)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    args = parser.parse_args()

    print("=== PUPPET TALK v5 - PyToon Characters ===", flush=True)
    
    # Pre-render episodes and merge for persistent RTMP
    eps = []
    for i in range(3):
        path = f"episodes/ep_init_{i}.mp4"
        os.makedirs('episodes', exist_ok=True)
        t0 = time.time()
        dur = render_episode_mp4(path)
        print(f"Pre-rendered episode {i+1}: {dur:.0f}s ({time.time()-t0:.0f}s render)", flush=True)
        eps.append(path)
    
    episode_counter = 3
    
    while True:
        concat_file = "episodes/concat_list.txt"
        with open(concat_file, 'w') as f:
            for ep in eps:
                f.write(f"file '{os.path.abspath(ep)}'\n")
        
        merged = f"episodes/merged_{episode_counter}.mp4"
        subprocess.run([FFMPEG, '-y', '-f', 'concat', '-safe', '0', '-i', concat_file,
            '-c', 'copy', merged], capture_output=True, timeout=120)
        
        print(f"\n>>> Streaming block ({len(eps)} episodes)...", flush=True)
        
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
        
        cmd = [FFMPEG, '-y', '-re', '-i', merged,
            '-c:v', 'libx264', '-preset', 'ultrafast', '-b:v', '2500k',
            '-maxrate', '2500k', '-bufsize', '5000k', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k', '-g', str(FPS*2),
            '-f', 'flv', args.rtmp]
        subprocess.run(cmd, capture_output=True, timeout=1800)
        
        for ep in eps:
            try: os.remove(ep)
            except: pass
        try: os.remove(merged)
        except: pass
        
        render_done.wait(timeout=300)
        eps = new_eps.copy() if new_eps else eps


if __name__ == '__main__':
    main()
