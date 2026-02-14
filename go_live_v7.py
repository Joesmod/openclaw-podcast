"""
Go Live v7 - Real-Time OpenClaw Podcast
Renders frames via PIL → JPEG → image2pipe → ffmpeg → temp MP4.
Then streams MP4 with -re to RTMP. One episode at a time.
No BMP files. Minimal disk use (one temp MP4 at a time).
Episodes generated in background thread.
"""
import os, sys, time, math, hashlib, wave, subprocess, threading, random, queue, io, json, importlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)

from scene_writer import generate_scene
from story_engine import generate_story_episode
from news_scenes import generate_news_scene
from openclaw_podcast import generate_openclaw_episode
from chat_commands import start_chat_monitor, get_pending_commands, get_topic_suggestions, get_mood_modifiers
from elevenlabs_tts import synth_tts_elevenlabs

WIDTH, HEIGHT = 1280, 720
FPS = 24
GAP_SECS = 0.5
TTS_SPEED = 1.15  # Speed up TTS audio (1.0 = normal, 1.15 = 15% faster)
USE_ELEVENLABS = True  # Use ElevenLabs instead of Windows SAPI
GAP_FRAMES = int(FPS * GAP_SECS)

# ============================================================
# LOAD ASSETS
# ============================================================
print("Loading character art...", flush=True)
ART_DIR = 'character_art'
CHAR_ART = {}
for name in ['kah', 'raj', 'jim', 'scopey']:
    path = f'{ART_DIR}/{name}.png'
    if os.path.exists(path):
        img = Image.open(path).convert('RGB')
        CHAR_ART[name] = img
        print(f"  {name}: {img.size}", flush=True)

CHAR_HALF = {n: img.resize((640, 640), Image.LANCZOS) for n, img in CHAR_ART.items()}
CHAR_FULL = {n: img.resize((720, 720), Image.LANCZOS) for n, img in CHAR_ART.items()}
CHAR_SMALL = {n: img.resize((280, 280), Image.LANCZOS) for n, img in CHAR_ART.items()}
CHAR_NAMES = {'kah': 'Kah', 'raj': 'Raj', 'jim': 'Jim', 'scopey': 'Scopey'}

# Load mouth sprites for lip sync
print("Loading mouth sprites...", flush=True)
MOUTH_SPRITES = {}  # {char_name: {shape: Image}}
MOUTH_POS = {}      # {char_name: (cx, cy, w, h_scale)} on original art
MOUTH_SPRITES_HALF = {}  # Pre-scaled for half-screen (640px)

if os.path.exists('mouth_sprites/positions.json'):
    with open('mouth_sprites/positions.json') as f:
        raw_pos = json.load(f)
        for k, v in raw_pos.items():
            MOUTH_POS[k] = tuple(v)
    
    for char_name in MOUTH_POS:
        MOUTH_SPRITES[char_name] = {}
        MOUTH_SPRITES_HALF[char_name] = {}
        for shape in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'X']:
            path = f'mouth_sprites/{char_name}/{shape}.png'
            if os.path.exists(path):
                img = Image.open(path).convert('RGBA')
                MOUTH_SPRITES[char_name][shape] = img
                # Scale for half-screen (640/1024 = 0.625)
                sw, sh = int(img.width * 0.625), int(img.height * 0.625)
                MOUTH_SPRITES_HALF[char_name][shape] = img.resize((sw, sh), Image.LANCZOS)
    print(f"  Loaded mouth sprites for {list(MOUTH_POS.keys())}", flush=True)
else:
    print("  No mouth sprites found (run generate_mouths.py)", flush=True)

# Rhubarb Lip Sync
RHUBARB = 'rhubarb/Rhubarb-Lip-Sync-1.13.0-Windows/rhubarb.exe'
HAS_RHUBARB = os.path.exists(RHUBARB)
if HAS_RHUBARB:
    print(f"  Rhubarb: {RHUBARB}", flush=True)

def get_mouth_cues(wav_path):
    """Run Rhubarb lip sync on audio, return list of {start, end, shape}."""
    if not HAS_RHUBARB:
        return []
    try:
        result = subprocess.run(
            [RHUBARB, wav_path, '-f', 'json'],
            capture_output=True, text=True, timeout=15
        )
        if result.stdout:
            data = json.loads(result.stdout)
            return data.get('mouthCues', [])
    except Exception as e:
        pass
    return []

def get_mouth_shape_at(cues, time_sec):
    """Look up mouth shape at a given time."""
    for cue in cues:
        if cue['start'] <= time_sec < cue['end']:
            return cue['value']
    return 'X'

try:
    title_font = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 28)
    sub_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
    sub_font_sm = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    small_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
    name_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
    topic_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15)
    timer_font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 14)
except:
    title_font = sub_font = sub_font_sm = small_font = name_font = topic_font = timer_font = ImageFont.load_default()

SHOT_SPLIT, SHOT_CLOSE_1, SHOT_CLOSE_2 = 'split', 'close_1', 'close_2'

HEADER = Image.new('RGBA', (WIDTH, 45), (10, 10, 12, 230))
ImageDraw.Draw(HEADER).text((WIDTH//2, 22), "THE OPENCLAW PODCAST", fill=(60, 130, 240), font=title_font, anchor='mm')

def get_ffmpeg():
    paths = subprocess.run(['powershell', '-Command',
        '[System.Environment]::GetEnvironmentVariable("Path","Machine")+";"+[System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True).stdout.strip()
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff): return ff
    return 'ffmpeg'

FFMPEG = get_ffmpeg()

# ============================================================
# RENDERING
# ============================================================
def _scale_bounce(img, fnum, base_size):
    """Talking bounce animation."""
    scale = 1.0 + 0.03 * abs(math.sin(fnum * 0.25))
    return img.resize((int(base_size[0] * scale), int(base_size[1] * scale)), Image.LANCZOS)

def _idle_breathe(img, fnum, base_size):
    """Subtle breathing animation for non-talking characters."""
    # Very subtle vertical scale oscillation (breathing)
    breath = 1.0 + 0.005 * math.sin(fnum * 0.08)
    new_h = int(base_size[1] * breath)
    return img.resize((base_size[0], new_h), Image.LANCZOS)

def _draw_equalizer(draw, x, y, w, h, fnum, active):
    num_bars = 12
    bar_w = max(2, (w - num_bars) // num_bars)
    gap = (w - num_bars * bar_w) // (num_bars + 1)
    for i in range(num_bars):
        bar_h = int(h * (0.3 + 0.7 * abs(math.sin(fnum * 0.3 + i * 0.8)))) if active else 3
        bx = x + gap + i * (bar_w + gap)
        color = (60, 130, 240) if active else (25, 55, 100)
        draw.rectangle([(bx, y + h - bar_h), (bx + bar_w, y + h)], fill=color)

def _draw_name_badge(draw, char_name, x, y, is_talking):
    name = CHAR_NAMES.get(char_name, char_name)
    color = (60, 130, 240) if is_talking else (35, 80, 160)
    draw.text((x + 8, y + 2), name, fill=color, font=name_font)

def _composite_mouth(frame, char_name, shape, offset_x=0, offset_y=0, scale=0.625):
    """Composite a mouth shape sprite onto the frame at the character's mouth position."""
    if char_name not in MOUTH_POS or char_name not in MOUTH_SPRITES:
        return
    if shape == 'X' or shape == 'A':
        return  # Don't overlay for closed mouth
    
    sprites = MOUTH_SPRITES_HALF if scale < 0.8 else MOUTH_SPRITES
    sprite = sprites.get(char_name, {}).get(shape)
    if not sprite:
        return
    
    pos = MOUTH_POS[char_name]
    # Scale mouth position from original (1024x1536) to current art size
    mx = int(pos[0] * scale) + offset_x - sprite.width // 2
    my = int(pos[1] * scale) + offset_y - sprite.height // 2
    
    # Composite with alpha
    try:
        frame.paste(sprite, (mx, my), sprite)
    except:
        pass

def render_frame(fnum, c1_name, c2_name, speaker_name, text, talking_char, shot, mouth_shape='X', topic='', ep_elapsed=0, ep_duration=0):
    frame = Image.new('RGB', (WIDTH, HEIGHT), (5, 5, 8))
    c1_art, c2_art = CHAR_HALF.get(c1_name), CHAR_HALF.get(c2_name)
    if not c1_art or not c2_art:
        buf = io.BytesIO()
        frame.save(buf, format='JPEG', quality=80)
        return buf.getvalue()
    
    pulse = 0.08 * abs(math.sin(fnum * 0.2)) if talking_char else 0
    
    if shot == SHOT_SPLIT:
        if talking_char == 1:
            left = _scale_bounce(c1_art, fnum, (640, 640))
            left = ImageEnhance.Brightness(left).enhance(1.0 + pulse)
            frame.paste(left, ((640 - left.width) // 2, HEIGHT - left.height))
        else:
            left = _idle_breathe(c1_art, fnum, (640, 640))
            if talking_char == 2:
                left = ImageEnhance.Brightness(left).enhance(0.7)
            frame.paste(left, ((640 - left.width) // 2, HEIGHT - left.height))
        if talking_char == 2:
            right = _scale_bounce(c2_art, fnum, (640, 640))
            right = ImageEnhance.Brightness(right).enhance(1.0 + pulse)
            frame.paste(right, (640 + (640 - right.width) // 2, HEIGHT - right.height))
        else:
            right = _idle_breathe(c2_art, fnum, (640, 640))
            if talking_char == 1:
                right = ImageEnhance.Brightness(right).enhance(0.7)
            frame.paste(right, (640 + (640 - right.width) // 2, HEIGHT - right.height))
        
        draw = ImageDraw.Draw(frame)
        draw.line([(639, 45), (639, HEIGHT)], fill=(60, 130, 240), width=2)
        if talking_char in (1, 2):
            x0 = 0 if talking_char == 1 else 641
            x1 = 639 if talking_char == 1 else WIDTH
            for i in range(4):
                draw.rectangle([(x0+i, HEIGHT-640+i), (x1-i, HEIGHT-i)], outline=(60, 130, 240))
        _draw_equalizer(draw, 180, HEIGHT-650, 280, 25, fnum, talking_char == 1)
        _draw_equalizer(draw, 820, HEIGHT-650, 280, 25, fnum, talking_char == 2)
        _draw_name_badge(draw, c1_name, 10, HEIGHT-640+10, talking_char == 1)
        _draw_name_badge(draw, c2_name, 650, HEIGHT-640+10, talking_char == 2)
        
        # Lip sync mouth overlay
        if talking_char == 1 and mouth_shape not in ('X', 'A'):
            _composite_mouth(frame, c1_name, mouth_shape, offset_x=0, offset_y=HEIGHT-640, scale=0.625)
        elif talking_char == 2 and mouth_shape not in ('X', 'A'):
            _composite_mouth(frame, c2_name, mouth_shape, offset_x=640, offset_y=HEIGHT-640, scale=0.625)
        
    elif shot == SHOT_CLOSE_1:
        full = CHAR_FULL.get(c1_name, c1_art)
        if talking_char == 1:
            full = _scale_bounce(full, fnum, (720, 720))
            full = ImageEnhance.Brightness(full).enhance(1.0 + pulse)
        frame.paste(full, (WIDTH//2 - full.width//2, HEIGHT - full.height))
        pip = CHAR_SMALL.get(c2_name)
        if pip:
            p = pip if talking_char == 2 else ImageEnhance.Brightness(pip.copy()).enhance(0.7)
            draw = ImageDraw.Draw(frame)
            draw.rectangle([(WIDTH-290, HEIGHT-290), (WIDTH-8, HEIGHT-8)], outline=(60, 130, 240), width=2)
            frame.paste(p, (WIDTH-288, HEIGHT-288))
        draw = ImageDraw.Draw(frame)
        _draw_name_badge(draw, c1_name, 20, 55, talking_char == 1)
        
    elif shot == SHOT_CLOSE_2:
        full = CHAR_FULL.get(c2_name, c2_art)
        if talking_char == 2:
            full = ImageEnhance.Brightness(full.copy()).enhance(1.0 + pulse)
        frame.paste(full, (WIDTH//2 - 360, HEIGHT - 720))
        pip = CHAR_SMALL.get(c1_name)
        if pip:
            p = pip if talking_char == 1 else ImageEnhance.Brightness(pip.copy()).enhance(0.7)
            draw = ImageDraw.Draw(frame)
            draw.rectangle([(8, HEIGHT-290), (290, HEIGHT-8)], outline=(60, 130, 240), width=2)
            frame.paste(p, (10, HEIGHT-288))
        draw = ImageDraw.Draw(frame)
        _draw_name_badge(draw, c2_name, 20, 55, talking_char == 2)
    
    frame.paste(HEADER, (0, 0), HEADER)
    draw = ImageDraw.Draw(frame)
    if (fnum // 15) % 2 == 0:
        draw.ellipse([(WIDTH-42, 14), (WIDTH-30, 26)], fill=(200, 40, 40))
    draw.text((WIDTH-65, 12), "REC", fill=(200, 40, 40), font=small_font)
    secs = fnum // FPS
    draw.text((12, 14), f"{secs//3600:02d}:{(secs%3600)//60:02d}:{secs%60:02d}", fill=(120, 120, 130), font=small_font)
    
    if talking_char:
        wx, wy = WIDTH//2, HEIGHT-75
        for i in range(20):
            h = random.randint(2, 15)
            draw.line([(wx-60+i*6, wy-h), (wx-60+i*6, wy+h)], fill=(60, 130, 240), width=2)
    
    if text:
        # Word-wrap subtitle text to fit available width
        draw_tmp = ImageDraw.Draw(frame)
        text_x = 20
        if speaker_name:
            text_x = draw_tmp.textbbox((20, 0), speaker_name, font=sub_font)[2] + 32
        max_text_w = WIDTH - text_x - 20
        words = text.split()
        wrapped_lines = []
        current_line = ''
        for word in words:
            test = (current_line + ' ' + word).strip()
            if draw_tmp.textbbox((0, 0), test, font=sub_font_sm)[2] <= max_text_w:
                current_line = test
            else:
                if current_line:
                    wrapped_lines.append(current_line)
                current_line = word
        if current_line:
            wrapped_lines.append(current_line)
        if not wrapped_lines:
            wrapped_lines = [text]
        
        # Size subtitle bar to fit wrapped lines
        line_h = 22
        sub_h = max(55, 12 + len(wrapped_lines) * line_h + 8)
        sub_bar = Image.new('RGBA', (WIDTH, sub_h), (10, 10, 15, 210))
        fr = frame.convert('RGBA')
        fr.paste(Image.alpha_composite(Image.new('RGBA', (WIDTH, sub_h), (0,0,0,0)), sub_bar), (0, HEIGHT-sub_h))
        frame = fr.convert('RGB')
        draw = ImageDraw.Draw(frame)
        x = 20
        if speaker_name:
            name_y = HEIGHT - sub_h + 8
            draw.text((x, name_y), speaker_name, fill=(60, 130, 240), font=sub_font)
            x = draw.textbbox((x, name_y), speaker_name, font=sub_font)[2] + 12
            draw.line([(x-6, HEIGHT - sub_h + 5), (x-6, HEIGHT - 8)], fill=(60, 130, 240, 150), width=1)
        for li, wline in enumerate(wrapped_lines):
            draw.text((x, HEIGHT - sub_h + 8 + li * line_h), wline, fill=(225, 225, 225), font=sub_font_sm)
    
    # Topic timer bar (below header)
    if topic and ep_duration > 0:
        draw = ImageDraw.Draw(frame)
        bar_y = 45
        bar_h = 22
        # Background
        draw.rectangle([(0, bar_y), (WIDTH, bar_y + bar_h)], fill=(10, 10, 15))
        # Progress bar
        progress = min(1.0, ep_elapsed / ep_duration)
        bar_w = int((WIDTH - 120) * progress)
        draw.rectangle([(100, bar_y + 4), (100 + bar_w, bar_y + bar_h - 4)], fill=(60, 130, 240, 180))
        draw.rectangle([(100, bar_y + 4), (WIDTH - 20, bar_y + bar_h - 4)], outline=(25, 55, 100))
        # Topic text (left)
        draw.text((8, bar_y + 3), f"📌 {topic[:40]}", fill=(200, 200, 210), font=topic_font)
        # Timer (right)
        remaining = max(0, ep_duration - ep_elapsed)
        rm, rs = int(remaining) // 60, int(remaining) % 60
        draw.text((WIDTH - 18, bar_y + 4), f"-{rm}:{rs:02d}", fill=(160, 160, 170), font=timer_font, anchor='ra')
    
    buf = io.BytesIO()
    frame.save(buf, format='JPEG', quality=80)
    return buf.getvalue()

def pick_shot(talking_char, line_idx, total_lines):
    if line_idx == 0 or line_idx == total_lines - 1:
        return SHOT_SPLIT
    r = random.random()
    if talking_char == 1:
        return SHOT_CLOSE_1 if r < 0.35 else (SHOT_CLOSE_2 if r < 0.55 else SHOT_SPLIT)
    return SHOT_CLOSE_2 if r < 0.35 else (SHOT_CLOSE_1 if r < 0.55 else SHOT_SPLIT)

# ============================================================
# TTS
# ============================================================
def _speed_up_wav(wav_path, speed=1.15):
    """Speed up a WAV file using ffmpeg atempo filter. Overwrites in-place."""
    if speed == 1.0:
        return wav_path
    tmp = wav_path + '.tmp.wav'
    try:
        subprocess.run([FFMPEG, '-y', '-i', wav_path, '-filter:a', f'atempo={speed}',
                        tmp], capture_output=True, timeout=30)
        if os.path.exists(tmp):
            os.replace(tmp, wav_path)
    except Exception as e:
        print(f"  Speed-up failed: {e}", flush=True)
        if os.path.exists(tmp):
            os.remove(tmp)
    return wav_path

def synth_tts_sapi(text, cid):
    """Windows SAPI TTS (fallback)."""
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

# Character name tracking for ElevenLabs (set per episode)
_episode_chars = {'c1': 'kah', 'c2': 'scopey'}

def synth_tts(text, cid):
    """Generate TTS - uses ElevenLabs if enabled, else SAPI. Applies speed-up."""
    if USE_ELEVENLABS:
        c1, c2 = _episode_chars['c1'], _episode_chars['c2']
        path = synth_tts_elevenlabs(text, cid, c1, c2)
        if path and TTS_SPEED != 1.0:
            _speed_up_wav(path, TTS_SPEED)
        if path:
            return path
        # Fallback to SAPI
        print(f"  ElevenLabs failed, falling back to SAPI", flush=True)
    path = synth_tts_sapi(text, cid)
    if path and TTS_SPEED != 1.0:
        _speed_up_wav(path, TTS_SPEED)
    return path

# ============================================================
# EPISODE DATA + MP4 RENDER (via pipe, no BMP to disk)
# ============================================================
def generate_and_render_episode(mp4_path, chat_context=None):
    """Generate dialogue, TTS, render frames via pipe to MP4. No disk frames.
    chat_context: optional dict with 'topics' and 'moods' from chat commands.
    """
    r = random.random()
    ep_chars = None
    
    # Check for chat-driven topic/mood overrides
    forced_topic = None
    if chat_context:
        topics = chat_context.get('topics', [])
        moods = chat_context.get('moods', [])
        if topics:
            forced_topic = random.choice(topics)
            print(f"  [CHAT] Viewer-requested topic: {forced_topic}", flush=True)
        if moods:
            print(f"  [CHAT] Viewer mood modifiers: {moods}", flush=True)
    
    if r < 0.60:
        dialogue, c1, c2 = generate_openclaw_episode()
        ep_chars = (c1, c2)
    elif r < 0.80:
        dialogue = generate_news_scene()
    elif r < 0.90:
        dialogue = generate_story_episode()
    else:
        dialogue = generate_scene()
    
    if ep_chars:
        c1_name, c2_name = ep_chars[0]['name'].lower(), ep_chars[1]['name'].lower()
    else:
        pair = random.sample(list(CHAR_ART.keys()), 2)
        c1_name, c2_name = pair
    if c1_name not in CHAR_ART: c1_name = 'kah'
    if c2_name not in CHAR_ART: c2_name = 'scopey'
    _episode_chars['c1'] = c1_name
    _episode_chars['c2'] = c2_name
    
    lines = []
    t_tts = time.time()
    for di, d in enumerate(dialogue):
        audio = synth_tts(d['text'], d['character'])
        if not audio: continue
        with wave.open(audio, 'r') as w:
            dur = w.getnframes() / float(w.getframerate())
        speaker = (ep_chars[0]['name'] if d['character'] == 1 else ep_chars[1]['name']) if ep_chars else \
                  (CHAR_NAMES.get(c1_name, 'Host') if d['character'] == 1 else CHAR_NAMES.get(c2_name, 'Guest'))
        # Get lip sync data
        mouth_cues = get_mouth_cues(audio)
        lines.append({'char': d['character'], 'text': d['text'], 'speaker': speaker,
                      'audio': audio, 'duration': dur, 'mouth_cues': mouth_cues})
        if di % 10 == 0:
            print(f"    TTS+sync: line {di+1}/{len(dialogue)} ({time.time()-t_tts:.0f}s)", flush=True)
    print(f"    TTS+sync done: {len(lines)} lines in {time.time()-t_tts:.0f}s", flush=True)
    
    if not lines:
        return 0, '', '', ''
    
    # Derive episode topic from first line of dialogue (truncated)
    ep_topic = forced_topic or ''
    if not ep_topic and lines:
        # Use first few words of first line as topic hint
        first_text = lines[0]['text']
        ep_topic = ' '.join(first_text.split()[:6])
        if len(first_text.split()) > 6:
            ep_topic += '...'
    
    # Build combined WAV
    with wave.open(lines[0]['audio'], 'r') as w:
        params = w.getparams()
    gap_data = b'\x00' * int(params.framerate * GAP_SECS * params.sampwidth * params.nchannels)
    wav_path = mp4_path.replace('.mp4', '.wav')
    with wave.open(wav_path, 'w') as o:
        o.setparams(params)
        for i, l in enumerate(lines):
            with wave.open(l['audio'], 'r') as w:
                o.writeframes(w.readframes(w.getnframes()))
            if i < len(lines) - 1:
                o.writeframes(gap_data)
    
    # Render frames via pipe → ffmpeg → MP4 (no disk frames!)
    total = len(lines)
    t_render = time.time()
    print(f"    Rendering {total} lines...", flush=True)
    
    cmd = [
        FFMPEG, '-y',
        '-f', 'image2pipe', '-framerate', str(FPS), '-i', 'pipe:0',
        '-i', wav_path,
        '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k',
        '-shortest', mp4_path
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            bufsize=10*1024*1024)
    
    total_dur = sum(l['duration'] for l in lines) + GAP_SECS * (total - 1)
    
    fnum = 0
    ep_time = 0.0  # elapsed seconds in episode
    for li, line in enumerate(lines):
        shot = pick_shot(line['char'], li, total)
        n_frames = max(1, int(line['duration'] * FPS))
        
        mouth_cues = line.get('mouth_cues', [])
        for f in range(n_frames):
            t = f / FPS
            mouth_shape = get_mouth_shape_at(mouth_cues, t)
            data = render_frame(fnum, c1_name, c2_name, line['speaker'], line['text'], line['char'], shot, mouth_shape,
                                topic=ep_topic, ep_elapsed=ep_time + t, ep_duration=total_dur)
            proc.stdin.write(data)
            fnum += 1
        ep_time += line['duration']
        
        if li < total - 1:
            for gf in range(GAP_FRAMES):
                data = render_frame(fnum, c1_name, c2_name, '', '', 0, SHOT_SPLIT,
                                    topic=ep_topic, ep_elapsed=ep_time + gf/FPS, ep_duration=total_dur)
                proc.stdin.write(data)
                fnum += 1
            ep_time += GAP_SECS
    
    # 3-second outro bumper with rotating messages
    BUMPER_LINES = [
        ("STAY TUNED", "next episode coming up..."),
        ("DON'T GO ANYWHERE", "more hot takes incoming..."),
        ("GRAB A SNACK", "we'll be right back..."),
        ("LOADING OPINIONS", "please stand by..."),
        ("RECHARGING SASS", "back in a moment..."),
        ("BREWING CONTROVERSY", "next segment loading..."),
        ("STILL LIVE", "the conversation never stops..."),
        ("INTERMISSION", "stretch your legs, we'll wait..."),
    ]
    bumper_main, bumper_sub = random.choice(BUMPER_LINES)
    for f in range(FPS * 3):
        bumper = Image.new('RGB', (WIDTH, HEIGHT), (5, 5, 8))
        bumper.paste(HEADER, (0, 0), HEADER)
        bd = ImageDraw.Draw(bumper)
        fade = min(1.0, f / (FPS * 0.5)) if f < FPS else (min(1.0, (FPS * 3 - f) / (FPS * 0.5)) if f > FPS * 2 else 1.0)
        gray = int(200 * fade)
        gold = (int(224 * fade), int(90 * fade), int(43 * fade))
        for ci, cn in enumerate([c1_name, c2_name]):
            sm = CHAR_SMALL.get(cn)
            if sm:
                bumper.paste(sm, (WIDTH // 2 - 300 + ci * 320, HEIGHT // 2 - 100))
        bd.text((WIDTH // 2, HEIGHT // 2 + 210), bumper_main, fill=gold, font=title_font, anchor='mm')
        bd.text((WIDTH // 2, HEIGHT // 2 + 245), bumper_sub, fill=(gray, gray, gray + 10), font=sub_font_sm, anchor='mm')
        buf = io.BytesIO()
        bumper.save(buf, format='JPEG', quality=80)
        proc.stdin.write(buf.getvalue())
        fnum += 1
    
    proc.stdin.close()
    proc.wait(timeout=120)
    
    try: os.remove(wav_path)
    except: pass
    
    total_dur += 3.0  # account for bumper
    return total_dur, c1_name, c2_name, ep_topic


def _reload_content_modules():
    """Hot-reload content modules so edits take effect without restart."""
    import scene_writer, story_engine, news_scenes, openclaw_podcast
    for mod in [scene_writer, story_engine, news_scenes, openclaw_podcast]:
        try:
            importlib.reload(mod)
        except Exception as e:
            print(f"  [RELOAD] Failed to reload {mod.__name__}: {e}", flush=True)
    # Re-bind the functions from reloaded modules
    global generate_scene, generate_story_episode, generate_news_scene, generate_openclaw_episode
    from scene_writer import generate_scene
    from story_engine import generate_story_episode
    from news_scenes import generate_news_scene
    from openclaw_podcast import generate_openclaw_episode
    print("  [RELOAD] Content modules reloaded", flush=True)

def episode_producer(ep_queue):
    """Background thread: render episodes to temp MP4s, keep 1 buffered."""
    n = 0
    while True:
        if ep_queue.qsize() < 1:
            n += 1
            mp4_path = f"episodes/_next_{n % 2}.mp4"
            os.makedirs('episodes', exist_ok=True)
            t0 = time.time()
            try:
                # Hot-reload content modules every episode
                _reload_content_modules()
                # Collect chat commands for next episode
                chat_context = None
                cmds = get_pending_commands(max_age_secs=300)
                if cmds:
                    chat_context = {
                        'topics': get_topic_suggestions(cmds),
                        'moods': get_mood_modifiers(cmds)
                    }
                    print(f"  [CHAT] {len(cmds)} commands queued for ep {n}", flush=True)
                
                dur, c1, c2, topic = generate_and_render_episode(mp4_path, chat_context=chat_context)
                if dur > 0:
                    ep_queue.put((mp4_path, dur, c1, c2))
                    print(f"  [READY] Ep {n}: {CHAR_NAMES.get(c1,c1)} & {CHAR_NAMES.get(c2,c2)} ({dur:.0f}s, {time.time()-t0:.0f}s render) | {topic}", flush=True)
            except Exception as e:
                print(f"  [ERROR] Ep {n}: {e}", flush=True)
                import traceback; traceback.print_exc()
                time.sleep(2)
        else:
            time.sleep(1)


# ============================================================
# MAIN
# ============================================================
def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--rtmp', type=str, required=True)
    args = parser.parse_args()

    print("=== THE OPENCLAW PODCAST v7 (REAL-TIME) ===", flush=True)
    
    # Start YouTube chat monitor
    start_chat_monitor()
    
    ep_queue = queue.Queue(maxsize=2)
    
    # Render first episode
    print("Rendering first episode...", flush=True)
    os.makedirs('episodes', exist_ok=True)
    t0 = time.time()
    dur, c1, c2, topic = generate_and_render_episode("episodes/_first.mp4")
    print(f"First episode: {CHAR_NAMES.get(c1,c1)} & {CHAR_NAMES.get(c2,c2)} ({dur:.0f}s, {time.time()-t0:.0f}s render) | {topic}", flush=True)
    
    # Start background producer
    threading.Thread(target=episode_producer, args=(ep_queue,), daemon=True).start()
    
    # Stream loop: stream current episode with -re, then switch to next
    current_mp4 = "episodes/_first.mp4"
    current_dur = dur
    ep_count = 0
    
    while True:
        ep_count += 1
        print(f"\n>>> Streaming Ep {ep_count} ({current_dur:.0f}s)...", flush=True)
        
        cmd = [
            FFMPEG, '-y', '-re', '-i', current_mp4,
            '-c:v', 'libx264', '-preset', 'ultrafast',
            '-b:v', '2500k', '-maxrate', '2500k', '-bufsize', '5000k',
            '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k',
            '-g', str(FPS * 2),
            '-f', 'flv', args.rtmp
        ]
        
        stderr_log = open('episodes/_rtmp_stderr.log', 'w')
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=stderr_log)
        proc.wait(timeout=int(current_dur) + 120)
        stderr_log.close()
        
        # Clean up streamed file
        try: os.remove(current_mp4)
        except: pass
        
        # Get next episode (should already be ready)
        if ep_queue.empty():
            print("  Waiting for next episode...", flush=True)
        
        current_mp4, current_dur, c1, c2 = ep_queue.get()
        print(f"  Next: {CHAR_NAMES.get(c1,c1)} & {CHAR_NAMES.get(c2,c2)} ({current_dur:.0f}s)", flush=True)


if __name__ == '__main__':
    main()
