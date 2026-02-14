"""
Knox Lane Intro Video - Pixel art animated video pitching Gumbo to Knox Lane.
3-character conversation: Kah, Scopey, Jim.
Uses pixel_chars.py renderer, ElevenLabs TTS, Rhubarb lip sync.
1080p, 24fps, outputs MP4.
"""
import os, sys, time, math, wave, subprocess, io, json, random
from pathlib import Path

os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
from pixel_chars import draw_character
from elevenlabs_tts import synth_tts_elevenlabs

WIDTH, HEIGHT = 1920, 1080
FPS = 24
GAP_SECS = 0.4
GAP_FRAMES = int(FPS * GAP_SECS)
TTS_SPEED = 1.15  # Speed up TTS audio (1.0 = normal)

# Rhubarb
RHUBARB = 'rhubarb/Rhubarb-Lip-Sync-1.13.0-Windows/rhubarb.exe'
HAS_RHUBARB = os.path.exists(RHUBARB)

def get_mouth_cues(wav_path):
    if not HAS_RHUBARB:
        return []
    try:
        result = subprocess.run(
            [RHUBARB, wav_path, '-f', 'json'],
            capture_output=True, text=True, timeout=60
        )
        stdout = result.stdout.strip()
        if stdout:
            data = json.loads(stdout)
            return data.get('mouthCues', [])
    except Exception as e:
        print(f"  Rhubarb error: {e}", flush=True)
    return []

def get_mouth_shape_at(cues, time_sec):
    for cue in cues:
        if cue['start'] <= time_sec < cue['end']:
            return cue['value']
    return 'X'

def get_ffmpeg():
    paths = subprocess.run(['powershell', '-Command',
        '[System.Environment]::GetEnvironmentVariable("Path","Machine")+";"+[System.Environment]::GetEnvironmentVariable("Path","User")'],
        capture_output=True, text=True).stdout.strip()
    for p in paths.split(';'):
        ff = os.path.join(p.strip(), 'ffmpeg.exe')
        if os.path.exists(ff): return ff
    return 'ffmpeg'

FFMPEG = get_ffmpeg()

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

# Fonts
try:
    title_font = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 36)
    sub_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 28)
    sub_font_sm = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
    small_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    name_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20)
    big_title_font = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 52)
    gumbo_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 32)
except:
    title_font = sub_font = sub_font_sm = small_font = name_font = big_title_font = gumbo_font = ImageFont.load_default()

# Character config
CHARS = {
    'kah': {'name': 'Kah', 'role': 'CEO', 'color': (220, 170, 55)},
    'scopey': {'name': 'Scopey', 'role': 'Engineering', 'color': (0, 255, 240)},
    'jim': {'name': 'Jim', 'role': 'Sales', 'color': (255, 140, 20)},
}

# Script — Knox Lane tailored pitch
DIALOGUE = [
    # Kah sets the stage
    {"char": "kah", "text": "Alright team, Knox Lane. Private equity firm. Their portfolio companies are services businesses heavy on humans doing transactional work. Manual processes, COTS platforms, back-office tasks that eat margin. That's our sweet spot."},

    # Scopey technical angle
    {"char": "scopey", "text": "So we're talking about injecting AI into existing workflows without ripping and replacing. RPA on steroids. Intelligent document processing, automated reconciliation, AI agents handling the repetitive stuff so their people can focus on actual value creation."},

    # Jim sales pitch
    {"char": "jim", "text": "Here's what makes this beautiful for a PE firm. Every portfolio company gets the same AI playbook. Gumbo drops in, automates the back office, and suddenly EBITDA margins jump across the entire portfolio. It's not one deal. It's a platform play."},

    # Kah ties it together
    {"char": "kah", "text": "Exactly. Gumbo's pod model means we can deploy fast across multiple portcos without building a massive bench. Founder-level oversight, AI-first engineering, and we scale with the portfolio. Tommy, this is how PE firms win the next decade."},

    # Scopey closes technical
    {"char": "scopey", "text": "And the best part? We're not pitching vaporware. We build production AI systems. LLMs, RAG pipelines, computer vision, the full stack. Knox Lane's portfolio companies get real automation, shipped fast, with measurable ROI from day one."},
]

# Pre-render character sprites at different sizes for caching
CHAR_CACHE = {}

def get_char_sprite(char_name, w, h, frame, mouth_shape='X', is_talking=False):
    blink = 1 if (frame % 120) >= 100 and (frame % 120) <= 103 else 0
    bounce = (frame % 6) < 3 if is_talking else 0
    key = (char_name, blink, mouth_shape, is_talking, bounce)
    if key not in CHAR_CACHE:
        small_size = 256
        img = draw_character(char_name, small_size, small_size, frame=frame, mouth_shape=mouth_shape, is_talking=is_talking)
        if w != small_size or h != small_size:
            img = img.resize((w, h), Image.NEAREST)
        CHAR_CACHE[key] = img
        if len(CHAR_CACHE) > 200:
            keys = list(CHAR_CACHE.keys())[:100]
            for k in keys:
                del CHAR_CACHE[k]
    return CHAR_CACHE[key]


def render_frame_3char(fnum, speaker_char, text, speaker_name, mouth_shape='X', topic='', ep_elapsed=0, ep_duration=0):
    frame = Image.new('RGB', (WIDTH, HEIGHT), (10, 5, 20))
    draw = ImageDraw.Draw(frame)
    
    char_names = ['kah', 'scopey', 'jim']
    slot_w = WIDTH // 3
    char_h = 448
    char_w = 448
    
    for i, cn in enumerate(char_names):
        is_talking = (cn == speaker_char)
        ms = mouth_shape if is_talking else 'X'
        
        sprite = get_char_sprite(cn, char_w, char_h, fnum, mouth_shape=ms, is_talking=is_talking)
        
        slot_x = i * slot_w
        cx = slot_x + (slot_w - char_w) // 2
        cy = HEIGHT - char_h + 20
        
        if speaker_char and not is_talking:
            sprite = ImageEnhance.Brightness(sprite.copy()).enhance(0.55)
        elif is_talking:
            bounce = int(3 * abs(math.sin(fnum * 0.25)))
            cy -= bounce
            sprite = ImageEnhance.Brightness(sprite.copy()).enhance(1.1)
        
        if sprite.mode == 'RGBA':
            frame.paste(sprite, (cx, cy), sprite)
        else:
            frame.paste(sprite, (cx, cy))
        
        info = CHARS[cn]
        badge_x = slot_x + 20
        badge_y = HEIGHT - char_h + 5
        name_color = info['color'] if is_talking else tuple(c // 3 for c in info['color'])
        draw.text((badge_x, badge_y), f"{info['name']}", fill=name_color, font=name_font)
        draw.text((badge_x, badge_y + 22), info['role'], fill=(100, 100, 110) if not is_talking else (160, 160, 170), font=small_font)
        
        if is_talking:
            eq_x = slot_x + 80
            eq_y = HEIGHT - char_h - 15
            for bi in range(16):
                bh = int(12 * abs(math.sin(fnum * 0.3 + bi * 0.7)))
                bx = eq_x + bi * 8
                draw.rectangle([(bx, eq_y - bh), (bx + 5, eq_y)], fill=info['color'])
    
    for i in range(1, 3):
        x = i * slot_w
        draw.line([(x, 60), (x, HEIGHT - 80)], fill=(220, 170, 55), width=2)
    
    # Header bar
    header = Image.new('RGBA', (WIDTH, 55), (15, 12, 18, 230))
    hd = ImageDraw.Draw(header)
    hd.text((WIDTH // 2, 27), "GUMBO × KNOX LANE", fill=(220, 170, 55), font=title_font, anchor='mm')
    frame.paste(Image.alpha_composite(Image.new('RGBA', (WIDTH, 55)), header).convert('RGB'), (0, 0))
    
    draw = ImageDraw.Draw(frame)
    
    if (fnum // 15) % 2 == 0:
        draw.ellipse([(WIDTH - 52, 18), (WIDTH - 38, 32)], fill=(200, 40, 40))
    draw.text((WIDTH - 80, 16), "REC", fill=(200, 40, 40), font=small_font)
    
    secs = fnum // FPS
    draw.text((15, 18), f"{secs // 3600:02d}:{(secs % 3600) // 60:02d}:{secs % 60:02d}", fill=(120, 120, 130), font=small_font)
    
    if topic and ep_duration > 0:
        bar_y = 55
        bar_h = 26
        draw.rectangle([(0, bar_y), (WIDTH, bar_y + bar_h)], fill=(10, 10, 15))
        progress = min(1.0, ep_elapsed / ep_duration)
        bar_w = int((WIDTH - 140) * progress)
        draw.rectangle([(120, bar_y + 5), (120 + bar_w, bar_y + bar_h - 5)], fill=(220, 170, 55))
        draw.rectangle([(120, bar_y + 5), (WIDTH - 20, bar_y + bar_h - 5)], outline=(80, 65, 35))
        draw.text((10, bar_y + 4), f"📌 {topic}", fill=(200, 200, 210), font=name_font)
        remaining = max(0, ep_duration - ep_elapsed)
        rm, rs = int(remaining) // 60, int(remaining) % 60
        draw.text((WIDTH - 20, bar_y + 5), f"-{rm}:{rs:02d}", fill=(160, 160, 170), font=small_font, anchor='ra')
    
    if text and speaker_name:
        text_x_start = 20
        name_bb = draw.textbbox((20, 0), speaker_name, font=sub_font)
        text_x = name_bb[2] + 30
        max_text_w = WIDTH - text_x - 30
        words = text.split()
        wrapped = []
        cur = ''
        for w in words:
            test = (cur + ' ' + w).strip()
            if draw.textbbox((0, 0), test, font=sub_font_sm)[2] <= max_text_w:
                cur = test
            else:
                if cur: wrapped.append(cur)
                cur = w
        if cur: wrapped.append(cur)
        if not wrapped: wrapped = [text]
        
        line_h = 28
        sub_h = max(60, 14 + len(wrapped) * line_h + 10)
        sub_bar = Image.new('RGBA', (WIDTH, sub_h), (10, 10, 15, 215))
        fr = frame.convert('RGBA')
        fr.paste(Image.alpha_composite(Image.new('RGBA', (WIDTH, sub_h)), sub_bar), (0, HEIGHT - sub_h))
        frame = fr.convert('RGB')
        draw = ImageDraw.Draw(frame)
        
        speaker_color = CHARS.get(speaker_char, {}).get('color', (220, 170, 55))
        draw.text((20, HEIGHT - sub_h + 10), speaker_name, fill=speaker_color, font=sub_font)
        x = draw.textbbox((20, HEIGHT - sub_h + 10), speaker_name, font=sub_font)[2] + 15
        draw.line([(x - 7, HEIGHT - sub_h + 8), (x - 7, HEIGHT - 8)], fill=speaker_color, width=1)
        
        for li, wline in enumerate(wrapped):
            draw.text((x, HEIGHT - sub_h + 10 + li * line_h), wline, fill=(225, 225, 225), font=sub_font_sm)
    
    buf = io.BytesIO()
    frame.save(buf, format='JPEG', quality=85)
    return buf.getvalue()


def render_intro_card(fnum, total_frames):
    frame = Image.new('RGB', (WIDTH, HEIGHT), (10, 5, 20))
    draw = ImageDraw.Draw(frame)
    
    fade = min(1.0, fnum / (FPS * 0.8))
    if fnum > total_frames - FPS:
        fade = max(0, (total_frames - fnum) / FPS)
    
    char_names = ['kah', 'scopey', 'jim']
    char_w, char_h = 256, 256
    for i, cn in enumerate(char_names):
        sprite = get_char_sprite(cn, char_w, char_h, fnum)
        cx = WIDTH // 2 - 450 + i * 320
        cy = HEIGHT // 2 - 80
        if sprite.mode == 'RGBA':
            frame.paste(sprite, (cx, cy), sprite)
        else:
            frame.paste(sprite, (cx, cy))
    
    draw = ImageDraw.Draw(frame)
    gold = tuple(int(c * fade) for c in (220, 170, 55))
    white = tuple(int(c * fade) for c in (220, 220, 230))
    cyan = tuple(int(c * fade) for c in (0, 255, 240))
    
    draw.text((WIDTH // 2, HEIGHT // 2 - 160), "GUMBO × KNOX LANE", fill=gold, font=big_title_font, anchor='mm')
    draw.text((WIDTH // 2, HEIGHT // 2 - 110), "AI-Powered Back-Office Automation", fill=cyan, font=gumbo_font, anchor='mm')
    draw.text((WIDTH // 2, HEIGHT // 2 + 240), "For PE portfolio companies ready to scale with AI", fill=white, font=sub_font_sm, anchor='mm')
    
    buf = io.BytesIO()
    frame.save(buf, format='JPEG', quality=85)
    return buf.getvalue()


def render_outro_card(fnum, total_frames):
    frame = Image.new('RGB', (WIDTH, HEIGHT), (10, 5, 20))
    draw = ImageDraw.Draw(frame)
    
    fade = min(1.0, fnum / (FPS * 0.5))
    if fnum > total_frames - FPS:
        fade = max(0, (total_frames - fnum) / FPS)
    
    gold = tuple(int(c * fade) for c in (220, 170, 55))
    white = tuple(int(c * fade) for c in (200, 200, 210))
    cyan = tuple(int(c * fade) for c in (0, 255, 240))
    orange = tuple(int(c * fade) for c in (255, 140, 20))
    
    draw.text((WIDTH // 2, HEIGHT // 2 - 100), "LET'S AUTOMATE TOGETHER", fill=gold, font=big_title_font, anchor='mm')
    draw.text((WIDTH // 2, HEIGHT // 2 - 40), "hellogumbo.com", fill=cyan, font=gumbo_font, anchor='mm')
    draw.text((WIDTH // 2, HEIGHT // 2 + 20), "Knox Lane × Gumbo", fill=orange, font=gumbo_font, anchor='mm')
    draw.text((WIDTH // 2, HEIGHT // 2 + 80), "AI-first automation for portfolio companies", fill=white, font=sub_font_sm, anchor='mm')
    
    buf = io.BytesIO()
    frame.save(buf, format='JPEG', quality=85)
    return buf.getvalue()


def main():
    workspace = Path(__file__).parent.parent
    mp4_path = str(workspace / 'knox_lane_intro.mp4')
    
    print("=== KNOX LANE INTRO VIDEO ===", flush=True)
    print(f"Output: {mp4_path}", flush=True)
    print(f"Resolution: {WIDTH}x{HEIGHT} @ {FPS}fps", flush=True)
    print(f"Rhubarb: {'YES' if HAS_RHUBARB else 'NO'}", flush=True)
    
    # TTS all lines
    lines = []
    for di, d in enumerate(DIALOGUE):
        cn = d['char']
        print(f"  TTS {di+1}/{len(DIALOGUE)} [{cn}]: {d['text'][:60]}...", flush=True)
        audio = synth_tts_elevenlabs(d['text'], 1, c1_name=cn, c2_name=cn)
        if not audio:
            print(f"    FAILED - skipping", flush=True)
            continue
        if TTS_SPEED != 1.0:
            _speed_up_wav(audio, TTS_SPEED)
        with wave.open(audio, 'r') as w:
            dur = w.getnframes() / float(w.getframerate())
        mouth_cues = get_mouth_cues(audio)
        lines.append({
            'char': cn,
            'text': d['text'],
            'speaker': CHARS[cn]['name'],
            'audio': audio,
            'duration': dur,
            'mouth_cues': mouth_cues,
        })
        print(f"    {dur:.1f}s, {len(mouth_cues)} mouth cues", flush=True)
    
    if not lines:
        print("No lines! Aborting.", flush=True)
        return
    
    print(f"\n  TTS done: {len(lines)} lines", flush=True)
    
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
    
    total_speech_dur = sum(l['duration'] for l in lines) + GAP_SECS * (len(lines) - 1)
    intro_dur = 3.0
    outro_dur = 4.0
    total_dur = intro_dur + total_speech_dur + outro_dur
    
    print(f"  Total duration: {total_dur:.1f}s (intro {intro_dur}s + speech {total_speech_dur:.1f}s + outro {outro_dur}s)", flush=True)
    
    # Build full WAV with silence padding
    full_wav_path = mp4_path.replace('.mp4', '_full.wav')
    intro_silence = b'\x00' * int(params.framerate * intro_dur * params.sampwidth * params.nchannels)
    outro_silence = b'\x00' * int(params.framerate * outro_dur * params.sampwidth * params.nchannels)
    with wave.open(full_wav_path, 'w') as o:
        o.setparams(params)
        o.writeframes(intro_silence)
        for i, l in enumerate(lines):
            with wave.open(l['audio'], 'r') as w:
                o.writeframes(w.readframes(w.getnframes()))
            if i < len(lines) - 1:
                o.writeframes(gap_data)
        o.writeframes(outro_silence)
    
    # Render frames via pipe to ffmpeg
    print(f"\n  Rendering frames...", flush=True)
    
    cmd = [
        FFMPEG, '-y',
        '-f', 'image2pipe', '-framerate', str(FPS), '-i', 'pipe:0',
        '-i', full_wav_path,
        '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k',
        '-shortest', mp4_path
    ]
    
    err_path = mp4_path.replace('.mp4', '_stderr.log')
    err_file = open(err_path, 'w')
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_file,
                            bufsize=10 * 1024 * 1024)
    
    fnum = 0
    t_start = time.time()
    
    # Intro card
    intro_frames = int(intro_dur * FPS)
    print(f"  Intro: {intro_frames} frames", flush=True)
    for f in range(intro_frames):
        data = render_intro_card(f, intro_frames)
        proc.stdin.write(data)
        fnum += 1
    
    # Dialogue
    ep_time = 0.0
    for li, line in enumerate(lines):
        n_frames = max(1, int(line['duration'] * FPS))
        mouth_cues = line.get('mouth_cues', [])
        
        if li % 3 == 0:
            elapsed = time.time() - t_start
            print(f"  Line {li+1}/{len(lines)} ({n_frames}f) [{line['char']}] {elapsed:.0f}s elapsed", flush=True)
        
        for f in range(n_frames):
            t = f / FPS
            mouth_shape = get_mouth_shape_at(mouth_cues, t)
            data = render_frame_3char(fnum, line['char'], line['text'], line['speaker'],
                                       mouth_shape=mouth_shape, topic="AI for PE Portfolio Companies",
                                       ep_elapsed=ep_time + t, ep_duration=total_speech_dur)
            proc.stdin.write(data)
            fnum += 1
        ep_time += line['duration']
        
        if li < len(lines) - 1:
            for gf in range(GAP_FRAMES):
                data = render_frame_3char(fnum, '', '', '', topic="AI for PE Portfolio Companies",
                                           ep_elapsed=ep_time + gf / FPS, ep_duration=total_speech_dur)
                proc.stdin.write(data)
                fnum += 1
            ep_time += GAP_SECS
    
    # Outro card
    outro_frames = int(outro_dur * FPS)
    print(f"  Outro: {outro_frames} frames", flush=True)
    for f in range(outro_frames):
        data = render_outro_card(f, outro_frames)
        proc.stdin.write(data)
        fnum += 1
    
    proc.stdin.close()
    print(f"  Waiting for ffmpeg...", flush=True)
    proc.wait(timeout=300)
    err_file.close()
    
    # Cleanup
    for p in [wav_path, full_wav_path]:
        try: os.remove(p)
        except: pass
    
    if os.path.exists(mp4_path):
        size_mb = os.path.getsize(mp4_path) / (1024 * 1024)
        print(f"\n✅ Done! {mp4_path} ({size_mb:.1f} MB, ~{total_dur:.0f}s, {fnum} frames)", flush=True)
        print(f"   Render time: {time.time() - t_start:.0f}s", flush=True)
    else:
        print("❌ FAILED - no output file", flush=True)
        if os.path.exists(err_path):
            with open(err_path) as f:
                print(f.read()[-1000:], flush=True)


if __name__ == '__main__':
    main()
