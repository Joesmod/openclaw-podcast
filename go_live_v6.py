"""
Go Live v6 - The OpenClaw Podcast
Uses AI-generated character art with talking indicators.
Split-screen podcast layout, persistent RTMP.
"""
import os, sys, time, math, hashlib, wave, struct, subprocess, shutil, threading, random, importlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)

from scene_writer import generate_scene
from story_engine import generate_story_episode
from news_scenes import generate_news_scene
from openclaw_podcast import generate_openclaw_episode

WIDTH, HEIGHT = 1280, 720
FPS = 30

# Load character art
print("Loading character art...", flush=True)
ART_DIR = 'character_art'
CHAR_ART = {}
for name in ['kah', 'raj', 'jim', 'scopey']:
    path = f'{ART_DIR}/{name}.png'
    if os.path.exists(path):
        img = Image.open(path).convert('RGB')
        CHAR_ART[name] = img
        print(f"  Loaded {name}: {img.size}", flush=True)

# Pre-scale character art for different shots
CHAR_HALF = {}  # Half-screen (split view)
CHAR_FULL = {}  # Full screen (close-up)
CHAR_SMALL = {} # Small (picture-in-picture)

for name, img in CHAR_ART.items():
    CHAR_HALF[name] = img.resize((640, 640), Image.LANCZOS)
    CHAR_FULL[name] = img.resize((720, 720), Image.LANCZOS)
    CHAR_SMALL[name] = img.resize((280, 280), Image.LANCZOS)

# Character name mapping
CHAR_NAMES = {
    'kah': 'Kah',
    'raj': 'Raj', 
    'jim': 'Jim',
    'scopey': 'Scopey',
}

# Fonts
try:
    title_font = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 28)
    sub_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
    sub_font_sm = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    small_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
    name_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
except:
    title_font = ImageFont.load_default()
    sub_font = title_font
    sub_font_sm = title_font
    small_font = title_font
    name_font = title_font

# Shot types
SHOT_SPLIT = 'split'        # Both characters side by side
SHOT_CLOSE_1 = 'close_1'    # Close-up on char 1 (with PiP of char 2)
SHOT_CLOSE_2 = 'close_2'    # Close-up on char 2 (with PiP of char 1)

# Pre-build the header bar
def make_header():
    bar = Image.new('RGBA', (WIDTH, 45), (15, 12, 18, 230))
    draw = ImageDraw.Draw(bar)
    draw.text((WIDTH//2, 22), "THE OPENCLAW PODCAST", fill=(220, 170, 55), font=title_font, anchor='mm')
    return bar

HEADER = make_header()


def _scale_bounce(img, fnum, base_size):
    """Scale image with a subtle bounce for talking animation."""
    scale = 1.0 + 0.03 * abs(math.sin(fnum * 0.25))
    new_w = int(base_size[0] * scale)
    new_h = int(base_size[1] * scale)
    return img.resize((new_w, new_h), Image.LANCZOS)

def _draw_equalizer(draw, x, y, w, h, fnum, active):
    """Draw an audio equalizer visualization."""
    num_bars = 12
    bar_w = max(2, (w - num_bars) // num_bars)
    gap = (w - num_bars * bar_w) // (num_bars + 1)
    for i in range(num_bars):
        if active:
            # Animated bar heights based on frame + position
            bar_h = int(h * (0.3 + 0.7 * abs(math.sin(fnum * 0.3 + i * 0.8))))
        else:
            bar_h = 3  # Flat line when not talking
        bx = x + gap + i * (bar_w + gap)
        by = y + h - bar_h
        color = (220, 170, 55) if active else (80, 65, 35)
        draw.rectangle([(bx, by), (bx + bar_w, y + h)], fill=color)

def render_frame_pil(fnum, c1_name, c2_name, speaker_name, text, talking_char, shot):
    """Render a frame with character art."""
    frame = Image.new('RGB', (WIDTH, HEIGHT), (15, 12, 18))
    draw = ImageDraw.Draw(frame)
    
    c1_art = CHAR_HALF.get(c1_name)
    c2_art = CHAR_HALF.get(c2_name)
    if not c1_art or not c2_art:
        return frame
    
    # Talking pulse effect (brightness oscillation)
    pulse = 0.08 * abs(math.sin(fnum * 0.2)) if talking_char else 0
    
    if shot == SHOT_SPLIT:
        # Side by side
        # Left character - apply bounce if talking
        if talking_char == 1:
            left_img = _scale_bounce(c1_art, fnum, (640, 640))
            enhancer = ImageEnhance.Brightness(left_img)
            left_img = enhancer.enhance(1.0 + pulse)
            # Center the bounced (slightly larger) image
            ox = (640 - left_img.width) // 2
            oy = HEIGHT - left_img.height
            frame.paste(left_img, (ox, oy))
        else:
            left_img = c1_art.copy()
            if talking_char == 2:
                enhancer = ImageEnhance.Brightness(left_img)
                left_img = enhancer.enhance(0.7)
            frame.paste(left_img, (0, HEIGHT - 640))
        
        # Right character
        if talking_char == 2:
            right_img = _scale_bounce(c2_art, fnum, (640, 640))
            enhancer = ImageEnhance.Brightness(right_img)
            right_img = enhancer.enhance(1.0 + pulse)
            ox = 640 + (640 - right_img.width) // 2
            oy = HEIGHT - right_img.height
            frame.paste(right_img, (ox, oy))
        else:
            right_img = c2_art.copy()
            if talking_char == 1:
                enhancer = ImageEnhance.Brightness(right_img)
                right_img = enhancer.enhance(0.7)
            frame.paste(right_img, (640, HEIGHT - 640))
        
        # Divider line
        draw = ImageDraw.Draw(frame)
        draw.line([(639, 45), (639, HEIGHT)], fill=(220, 170, 55), width=2)
        
        # Talking indicator - glow border on speaker
        if talking_char == 1:
            for i in range(4):
                draw.rectangle([(i, HEIGHT-640+i), (639-i, HEIGHT-i)], outline=(220, 170, 55))
        elif talking_char == 2:
            for i in range(4):
                draw.rectangle([(641+i, HEIGHT-640+i), (WIDTH-i, HEIGHT-i)], outline=(220, 170, 55))
        
        # Audio equalizer under each character
        _draw_equalizer(draw, 180, HEIGHT - 650, 280, 25, fnum, talking_char == 1)
        _draw_equalizer(draw, 820, HEIGHT - 650, 280, 25, fnum, talking_char == 2)
        
        # Name badges
        _draw_name_badge(draw, c1_name, 10, HEIGHT - 640 + 10, talking_char == 1)
        _draw_name_badge(draw, c2_name, 650, HEIGHT - 640 + 10, talking_char == 2)
        
    elif shot == SHOT_CLOSE_1:
        full = CHAR_FULL.get(c1_name, c1_art)
        if talking_char == 1:
            full = _scale_bounce(full, fnum, (720, 720))
            enhancer = ImageEnhance.Brightness(full)
            full = enhancer.enhance(1.0 + pulse)
        frame.paste(full, (WIDTH//2 - full.width//2, HEIGHT - full.height))
        
        # PiP in corner
        pip = CHAR_SMALL.get(c2_name)
        if pip:
            pip_img = pip.copy()
            if talking_char != 2:
                enhancer = ImageEnhance.Brightness(pip_img)
                pip_img = enhancer.enhance(0.7)
            # PiP border
            draw = ImageDraw.Draw(frame)
            draw.rectangle([(WIDTH-290, HEIGHT-290), (WIDTH-8, HEIGHT-8)], outline=(220, 170, 55), width=2)
            frame.paste(pip_img, (WIDTH - 288, HEIGHT - 288))
        
        draw = ImageDraw.Draw(frame)
        _draw_name_badge(draw, c1_name, 20, 55, talking_char == 1)
        
    elif shot == SHOT_CLOSE_2:
        full = CHAR_FULL.get(c2_name, c2_art)
        if talking_char == 2:
            enhancer = ImageEnhance.Brightness(full)
            full = enhancer.enhance(1.0 + pulse)
        frame.paste(full, (WIDTH//2 - 360, HEIGHT - 720))
        
        pip = CHAR_SMALL.get(c1_name)
        if pip:
            pip_img = pip.copy()
            if talking_char != 1:
                enhancer = ImageEnhance.Brightness(pip_img)
                pip_img = enhancer.enhance(0.7)
            draw = ImageDraw.Draw(frame)
            draw.rectangle([(8, HEIGHT-290), (290, HEIGHT-8)], outline=(220, 170, 55), width=2)
            frame.paste(pip_img, (10, HEIGHT - 288))
        
        draw = ImageDraw.Draw(frame)
        _draw_name_badge(draw, c2_name, 20, 55, talking_char == 2)
    
    # Header overlay
    frame.paste(HEADER, (0, 0), HEADER)
    
    draw = ImageDraw.Draw(frame)
    
    # REC indicator
    if (fnum // 20) % 2 == 0:
        draw.ellipse([(WIDTH-42, 14), (WIDTH-30, 26)], fill=(200, 40, 40))
    draw.text((WIDTH - 65, 12), "REC", fill=(200, 40, 40), font=small_font)
    
    # Timecode
    secs = fnum // FPS
    tc = f"{secs//3600:02d}:{(secs%3600)//60:02d}:{secs%60:02d}"
    draw.text((12, 14), tc, fill=(120, 120, 130), font=small_font)
    
    # Audio waveform indicator for talking character
    if talking_char:
        wave_x = WIDTH // 2
        wave_y = HEIGHT - 75
        for i in range(20):
            h = random.randint(2, 15) if talking_char else 2
            x = wave_x - 60 + i * 6
            draw.line([(x, wave_y - h), (x, wave_y + h)], fill=(220, 170, 55), width=2)
    
    # Subtitle bar at bottom
    if text:
        sub_bar = Image.new('RGBA', (WIDTH, 55), (10, 10, 15, 200))
        frame_rgba = frame.convert('RGBA')
        frame_rgba.paste(Image.alpha_composite(Image.new('RGBA', (WIDTH, 55), (0,0,0,0)), sub_bar),
                        (0, HEIGHT - 55))
        frame = frame_rgba.convert('RGB')
        draw = ImageDraw.Draw(frame)
        x = 20
        if speaker_name:
            draw.text((x, HEIGHT - 45), speaker_name, fill=(220, 170, 55), font=sub_font)
            bbox = draw.textbbox((x, HEIGHT - 45), speaker_name, font=sub_font)
            x = bbox[2] + 12
            draw.line([(x - 6, HEIGHT - 48), (x - 6, HEIGHT - 15)], fill=(220, 170, 55, 150), width=1)
        draw.text((x, HEIGHT - 42), text, fill=(225, 225, 225), font=sub_font_sm)
    
    return frame


def _draw_name_badge(draw, char_name, x, y, is_talking):
    """Draw a character name badge."""
    name = CHAR_NAMES.get(char_name, char_name)
    color = (220, 170, 55) if is_talking else (120, 100, 60)
    bg_color = (30, 25, 20, 180) if is_talking else (20, 18, 15, 120)
    
    bbox = draw.textbbox((0, 0), name, font=name_font)
    w = bbox[2] - bbox[0] + 16
    h = bbox[3] - bbox[1] + 8
    
    badge = Image.new('RGBA', (w, h), bg_color)
    badge_draw = ImageDraw.Draw(badge)
    badge_draw.text((8, 2), name, fill=color, font=name_font)
    
    # Can't easily composite here, just draw text directly
    draw.text((x + 8, y + 2), name, fill=color, font=name_font)


def pick_shot(talking_char, line_idx, total_lines):
    if line_idx == 0 or line_idx == total_lines - 1:
        return SHOT_SPLIT
    r = random.random()
    if talking_char == 1:
        if r < 0.35: return SHOT_CLOSE_1
        elif r < 0.55: return SHOT_CLOSE_2  # Show listener reaction
        else: return SHOT_SPLIT
    else:
        if r < 0.35: return SHOT_CLOSE_2
        elif r < 0.55: return SHOT_CLOSE_1
        else: return SHOT_SPLIT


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
$s.SelectVoice($v[{cid-1} % $v.Count].VoiceInfo.Name)
$s.Rate = {'-1' if cid==2 else '0'}
$s.SetOutputToWaveFile("{p.replace(os.sep, '/')}")
$s.Speak("{safe}")
$s.Dispose()
'''
    subprocess.run(['powershell', '-Command', ps], capture_output=True, timeout=30)
    return p if os.path.exists(p) else None

def get_ffmpeg():
    paths = subprocess.run(['powershell','-Command',
        '[System.Environment]::GetEnvironmentVariable("Path","Machine")+";"+[System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True).stdout.strip()
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff): return ff
    return 'ffmpeg'

FFMPEG = get_ffmpeg()

# Character name mapping for episode pairs
CHAR_KEY_MAP = {
    'kah': 'kah', 'raj': 'raj', 'jim': 'jim', 'scopey': 'scopey'
}


def render_episode_mp4(output_mp4):
    # Hot-reload content modules so file edits take effect without restart
    import scene_writer as _sw, story_engine as _se, news_scenes as _ns, openclaw_podcast as _op
    importlib.reload(_sw); importlib.reload(_se); importlib.reload(_ns); importlib.reload(_op)
    _generate_scene = _sw.generate_scene
    _generate_story_episode = _se.generate_story_episode
    _generate_news_scene = _ns.generate_news_scene
    _generate_openclaw_episode = _op.generate_openclaw_episode

    # Generate dialogue
    r = random.random()
    ep_chars = None
    if r < 0.60:
        dialogue, c1, c2 = _generate_openclaw_episode()
        ep_chars = (c1, c2)
    elif r < 0.80:
        dialogue = _generate_news_scene()
    elif r < 0.90:
        dialogue = _generate_story_episode()
    else:
        dialogue = _generate_scene()
    
    # Determine which character art to use
    if ep_chars:
        c1_name = ep_chars[0]['name'].lower()
        c2_name = ep_chars[1]['name'].lower()
    else:
        # For non-podcast episodes, use random pair
        pair = random.sample(list(CHAR_ART.keys()), 2)
        c1_name, c2_name = pair[0], pair[1]
    
    # Ensure we have art for these characters
    if c1_name not in CHAR_ART: c1_name = 'kah'
    if c2_name not in CHAR_ART: c2_name = 'scopey'
    
    lines = []
    for d in dialogue:
        audio = synth_tts(d['text'], d['character'])
        if not audio: continue
        with wave.open(audio,'r') as w: dur = w.getnframes()/float(w.getframerate())
        lines.append({'char':d['character'],'text':d['text'],'audio':audio,'duration':dur})
    if not lines: return 0
    
    with wave.open(lines[0]['audio'],'r') as w: params=w.getparams()
    gap_data = b'\x00'*int(params.framerate*0.5*params.sampwidth*params.nchannels)
    wav_path = output_mp4.replace('.mp4','.wav')
    with wave.open(wav_path,'w') as o:
        o.setparams(params)
        for i,l in enumerate(lines):
            with wave.open(l['audio'],'r') as w: o.writeframes(w.readframes(w.getnframes()))
            if i<len(lines)-1: o.writeframes(gap_data)
    
    fd = output_mp4.replace('.mp4','_f')
    os.makedirs(fd, exist_ok=True)
    total_lines = len(lines)
    
    # Calculate frames per line based on audio duration
    fnum = 0
    gap_frames = int(FPS * 0.5)
    
    for li, line in enumerate(lines):
        if ep_chars:
            speaker = ep_chars[0]['name'] if line['char'] == 1 else ep_chars[1]['name']
        else:
            speaker = CHAR_NAMES.get(c1_name, 'Host') if line['char'] == 1 else CHAR_NAMES.get(c2_name, 'Guest')
        
        shot = pick_shot(line['char'], li, total_lines)
        n_frames = max(1, int(line['duration'] * FPS))
        
        for f in range(n_frames):
            frame = render_frame_pil(fnum, c1_name, c2_name, speaker, line['text'], line['char'], shot)
            frame.save(f"{fd}/f_{fnum:06d}.bmp")
            fnum += 1
        
        # Gap between lines
        if li < len(lines) - 1:
            for f in range(gap_frames):
                frame = render_frame_pil(fnum, c1_name, c2_name, '', '', 0, SHOT_SPLIT)
                frame.save(f"{fd}/f_{fnum:06d}.bmp")
                fnum += 1
    
    # Mix background music if available
    bgm_path = 'bgm_metal.wav'
    if os.path.exists(bgm_path):
        subprocess.run([FFMPEG,'-y','-framerate',str(FPS),'-i',f'{fd}/f_%06d.bmp',
            '-i',wav_path,'-stream_loop','-1','-i',bgm_path,
            '-filter_complex','[1:a][2:a]amix=inputs=2:duration=first:weights=1 0.15[aout]',
            '-map','0:v','-map','[aout]',
            '-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',
            '-shortest',output_mp4], capture_output=True, timeout=600)
    else:
        subprocess.run([FFMPEG,'-y','-framerate',str(FPS),'-i',f'{fd}/f_%06d.bmp','-i',wav_path,
            '-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',
            '-shortest',output_mp4], capture_output=True, timeout=600)
    shutil.rmtree(fd, ignore_errors=True)
    try: os.remove(wav_path)
    except: pass
    return sum(l['duration'] for l in lines) + 0.5*(len(lines)-1)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    args = parser.parse_args()

    print("=== THE OPENCLAW PODCAST v6 ===", flush=True)
    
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
