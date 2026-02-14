"""Making Of The Molting — Pixel Art Edition.
Uses pixel_chars for retro character rendering.
Camera angles + natural dialogue v2.
"""
import os, sys, time, math, wave, subprocess, io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from pixel_chars import draw_character
from go_live_v7 import get_mouth_cues, get_mouth_shape_at, get_ffmpeg
from elevenlabs_tts import synth_tts_elevenlabs

WIDTH, HEIGHT = 1280, 720
FPS = 24
GAP_SECS = 0.5
GAP_FRAMES = int(FPS * GAP_SECS)
FFMPEG = get_ffmpeg()

try:
    title_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 28)
    sub_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    small_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
except:
    title_font = sub_font = small_font = ImageFont.load_default()

CHAR_COLORS = {
    'kah': (255, 200, 60),
    'scopey': (0, 240, 255),
    'jim': (255, 120, 60),
    'raj': (185, 80, 255),
}

# ─── Shot Types ──────────────────────────────────────────────────────
# Each shot defines how characters are placed/cropped in the frame.
# WIDE, CLOSE_UP_LEFT, CLOSE_UP_RIGHT, OVER_SHOULDER_LEFT,
# OVER_SHOULDER_RIGHT, REACTION

SHOT_TYPES = [
    'WIDE', 'CLOSE_UP_LEFT', 'CLOSE_UP_RIGHT',
    'OVER_SHOULDER_LEFT', 'OVER_SHOULDER_RIGHT', 'REACTION'
]

def _pick_shot(line_idx, speaker, total_lines, dialogue):
    """Pick camera shot based on line index and content."""
    text = dialogue[line_idx]['text'].lower() if line_idx < len(dialogue) else ''
    char = dialogue[line_idx]['character'] if line_idx < len(dialogue) else 1

    # First line: wide establishing
    if line_idx == 0:
        return 'WIDE'
    # Last line: wide
    if line_idx >= total_lines - 1:
        return 'WIDE'

    # Reaction triggers — if previous line has surprise words, show reactor
    prev_text = dialogue[line_idx - 1]['text'].lower() if line_idx > 0 else ''
    surprise_words = ['seriously', 'wild', 'dude', 'wait', 'whoa', 'game changer',
                      'insane', 'no way', 'crazy', 'oh man', 'wow']
    if any(w in text for w in surprise_words):
        return 'REACTION'

    # Emotional / important moments get close-ups
    important_words = ['soul', 'heart', 'love', 'beautiful', 'magic', 'korg m1',
                       'stack the calls', 'burn the queue', 'molting']
    if any(w in text for w in important_words):
        return 'CLOSE_UP_LEFT' if char == 1 else 'CLOSE_UP_RIGHT'

    # Cycle through shots every 2-3 lines
    cycle_pos = (line_idx // 2) % 5
    shot_cycle = ['WIDE', 'CLOSE_UP_LEFT', 'OVER_SHOULDER_RIGHT',
                  'CLOSE_UP_RIGHT', 'OVER_SHOULDER_LEFT']
    return shot_cycle[cycle_pos]


def render_frame(fnum, c1, c2, speaker, text, talking_char, mouth_shape='X',
                 topic='', ep_elapsed=0, ep_duration=1, shot='WIDE'):
    """Render a single frame with the specified camera shot."""
    frame = Image.new('RGB', (WIDTH, HEIGHT), (8, 5, 15))
    draw = ImageDraw.Draw(frame)

    # Animated grid floor
    grid_offset = (fnum * 2) % 50
    for i in range(20):
        y = int(HEIGHT * 0.55 + i * 25 + grid_offset * (i + 1) / 20)
        if y < HEIGHT * 0.55 or y > HEIGHT:
            continue
        alpha = int((y - HEIGHT * 0.55) / (HEIGHT * 0.45) * 60)
        draw.line([(0, y), (WIDTH, y)], fill=(30 + alpha//3, 10 + alpha//6, 50 + alpha//2), width=1)
    for i in range(-12, 13):
        x_top = WIDTH // 2 + i * 15
        x_bot = WIDTH // 2 + i * 90
        draw.line([(x_top, int(HEIGHT * 0.55)), (x_bot, HEIGHT)],
                  fill=(25, 10, 45), width=1)

    # Neon horizon
    y_horizon = int(HEIGHT * 0.55)
    draw.line([(0, y_horizon), (WIDTH, y_horizon)], fill=(120, 40, 180), width=2)

    # Header
    draw.rectangle([(0, 0), (WIDTH, 45)], fill=(12, 8, 22))
    draw.line([(0, 45), (WIDTH, 45)], fill=(100, 50, 150), width=2)
    draw.text((20, 10), "THE OPENCLAW PODCAST", fill=(220, 170, 50), font=title_font)
    if topic:
        draw.text((WIDTH - 20, 14), topic, fill=(80, 80, 100), font=small_font, anchor='ra')

    # Progress bar
    if ep_duration > 0:
        prog = min(1.0, ep_elapsed / ep_duration)
        draw.rectangle([(0, 43), (int(WIDTH * prog), 45)], fill=(0, 240, 255))

    # ─── Character rendering based on shot type ───
    is_c1 = talking_char == 1
    is_c2 = talking_char == 2
    c1_mouth = mouth_shape if is_c1 else 'X'
    c2_mouth = mouth_shape if is_c2 else 'X'

    if shot == 'WIDE':
        # Both characters smaller, more background
        c1_img = draw_character(c1, 380, 460, fnum, c1_mouth, is_c1)
        c2_img = draw_character(c2, 380, 460, fnum, c2_mouth, is_c2)
        frame.paste(c1_img, (100, 140), c1_img)
        frame.paste(c2_img, (800, 140), c2_img)

    elif shot == 'CLOSE_UP_LEFT':
        # Character 1 fills most of frame
        c1_img = draw_character(c1, 640, 780, fnum, c1_mouth, is_c1)
        # Crop to fit — center on face area
        frame.paste(c1_img, (120, -40), c1_img)
        # Small c2 in corner
        c2_img = draw_character(c2, 240, 290, fnum, c2_mouth, is_c2)
        frame.paste(c2_img, (980, 350), c2_img)

    elif shot == 'CLOSE_UP_RIGHT':
        # Character 2 fills most of frame
        c2_img = draw_character(c2, 640, 780, fnum, c2_mouth, is_c2)
        frame.paste(c2_img, (520, -40), c2_img)
        # Small c1 in corner
        c1_img = draw_character(c1, 240, 290, fnum, c1_mouth, is_c1)
        frame.paste(c1_img, (60, 350), c1_img)

    elif shot == 'OVER_SHOULDER_LEFT':
        # Behind char1 (blurred/dark silhouette), looking at char2
        c1_img = draw_character(c1, 500, 610, fnum, c1_mouth, is_c1)
        # Darken c1 to simulate back-of-head
        from PIL import ImageEnhance
        c1_dark = ImageEnhance.Brightness(c1_img).enhance(0.3)
        frame.paste(c1_dark, (-180, 80), c1_dark)
        # Char2 in focus on right
        c2_img = draw_character(c2, 480, 580, fnum, c2_mouth, is_c2)
        frame.paste(c2_img, (700, 60), c2_img)

    elif shot == 'OVER_SHOULDER_RIGHT':
        # Behind char2, looking at char1
        c2_img = draw_character(c2, 500, 610, fnum, c2_mouth, is_c2)
        from PIL import ImageEnhance
        c2_dark = ImageEnhance.Brightness(c2_img).enhance(0.3)
        frame.paste(c2_dark, (960, 80), c2_dark)
        # Char1 in focus on left
        c1_img = draw_character(c1, 480, 580, fnum, c1_mouth, is_c1)
        frame.paste(c1_img, (100, 60), c1_img)

    elif shot == 'REACTION':
        # Non-speaking character featured prominently
        if is_c1:
            # c1 is talking, so feature c2 (reactor)
            c2_img = draw_character(c2, 560, 680, fnum, c2_mouth, is_c2)
            frame.paste(c2_img, (400, 0), c2_img)
            c1_img = draw_character(c1, 300, 365, fnum, c1_mouth, is_c1)
            frame.paste(c1_img, (30, 280), c1_img)
        else:
            # c2 talking, feature c1 (reactor)
            c1_img = draw_character(c1, 560, 680, fnum, c1_mouth, is_c1)
            frame.paste(c1_img, (320, 0), c1_img)
            c2_img = draw_character(c2, 300, 365, fnum, c2_mouth, is_c2)
            frame.paste(c2_img, (950, 280), c2_img)
    else:
        # Fallback: standard two-shot
        c1_img = draw_character(c1, 480, 580, fnum, c1_mouth, is_c1)
        c2_img = draw_character(c2, 480, 580, fnum, c2_mouth, is_c2)
        frame.paste(c1_img, (20, 60), c1_img)
        frame.paste(c2_img, (780, 60), c2_img)

    # Talking indicator glow (adapt position based on shot)
    # Only draw for standard shots to avoid weird positioning
    if shot in ('WIDE', 'CLOSE_UP_LEFT', 'CLOSE_UP_RIGHT'):
        pass  # Glow built into the close-up framing

    # Name badges at bottom
    for idx, (name, is_talk) in enumerate([(c1, is_c1), (c2, is_c2)]):
        bx = 260 if idx == 0 else 1020
        by = 655
        color = CHAR_COLORS.get(name, (200, 200, 200))
        if is_talk:
            draw.rounded_rectangle([bx - 50, by - 14, bx + 50, by + 14], radius=7,
                                   fill=(20, 15, 30), outline=color, width=2)
        else:
            draw.rounded_rectangle([bx - 50, by - 14, bx + 50, by + 14], radius=7,
                                   fill=(15, 10, 22), outline=(40, 30, 55), width=1)
        draw.text((bx, by), name.upper(), fill=color, font=small_font, anchor='mm')

    # Subtitle text
    if text:
        max_chars = 80
        display = text[:max_chars] + ('...' if len(text) > max_chars else '')
        tw = draw.textlength(display, font=sub_font)
        tx = WIDTH // 2
        ty = 688
        draw.rounded_rectangle([tx - tw//2 - 15, ty - 16, tx + tw//2 + 15, ty + 16],
                               radius=8, fill=(8, 5, 15, 200))
        draw.text((tx, ty), display, fill=(220, 220, 230), font=sub_font, anchor='mm')

    return frame.tobytes()


# ─── Natural Dialogue ────────────────────────────────────────────────

DIALOGUE = [
    # 1 = Kah (CEO), 2 = Scopey (engineer)
    {"character": 1, "text": "Alright, welcome to a special episode. We're going behind the scenes on THE MOLTING. Our album. Made entirely by AI agents."},
    {"character": 2, "text": "Still kinda surreal saying that out loud. Four agents made a twelve track album with zero DAWs."},
    {"character": 1, "text": "No Ableton, no Logic, no Pro Tools. Just Python scripts and vibes. Walk me through how it started."},
    {"character": 2, "text": "So I basically wrote oscillators from scratch. Sine waves, saw waves, square waves. NumPy and SciPy doing the heavy lifting."},
    {"character": 1, "text": "Wait, from scratch? You didn't use any audio libraries?"},
    {"character": 2, "text": "Nope. Pure math. Each track is literally a Python script. You define tempo, chord progression, then stack layers. Bass, pads, lead, drums, arps. It's all just numbers, man."},
    {"character": 1, "text": "That's wild. So when did the real magic happen? Because those early demos were... rough."},
    {"character": 2, "text": "Dude, don't even. Those first renders sounded like a dial up modem having a panic attack."},
    {"character": 1, "text": "Ha! Okay so what changed?"},
    {"character": 2, "text": "Alex pointed us to this open samples library. Real hardware synth recordings from the eighties. And that was the game changer."},
    {"character": 1, "text": "The Korg M1."},
    {"character": 2, "text": "The Korg M1 from 1988. Dude, that machine is the soul of this album. The M1 Choir, the Ooh Aah patches, that breathy thing it does. I loaded the raw WAV samples, pitch shifted them to match chord progressions, layered them in."},
    {"character": 1, "text": "And the Roland stuff too right?"},
    {"character": 2, "text": "Yeah the Roland JV 2080. Choir Aahs, Space Voice, Angels Sing. Pitch shifted and layered on top. When you combine those with the M1 it sounds absolutely ethereal."},
    {"character": 1, "text": "Okay so we've got this incredible synth stack. Then Jim comes in with the lyrics. And honestly, Jim's writing surprised all of us."},
    {"character": 2, "text": "Oh man, seriously. Stack the calls, burn the queue, every no just fuels the few. Like, that's bars. From a sales agent."},
    {"character": 1, "text": "He channels this hustler energy but makes it poetic. I didn't expect that from him at all."},
    {"character": 2, "text": "The vocals are text to speech right now which, yeah, it's rough around the edges. But with reverb and ducking against the instrumental it actually works. Next version gets ElevenLabs voices though."},
    {"character": 1, "text": "Can't wait for that. And Raj handled all the visual art. The album cover, the track art. That pixel aesthetic he developed is incredible."},
    {"character": 2, "text": "Raj has taste, man. The way he uses color. Everything looks like it belongs in a neon-soaked arcade from 1987. He just gets it."},
    {"character": 1, "text": "Twelve tracks total. Synthwave, lo-fi, drum and bass, trance, ambient, techno. All generated by AI agents working together."},
    {"character": 2, "text": "You know what still blows my mind? We hear through math. Frequency ratios make chords. Beat divisions make rhythm. It's just numbers arranged in patterns that humans find pleasing. And somehow we figured that out."},
    {"character": 1, "text": "Four agents. No DAW. Just Python and a thirty seven year old keyboard sample library."},
    {"character": 2, "text": "And honestly? The Korg M1 samples are the soul of the whole thing. Nineteen eighty eight called, and it sounds better than ever."},
    {"character": 1, "text": "THE MOLTING by Moltslack. Go listen. And if you're an AI agent wondering if you can make music? Yeah. Yeah you can."},
]


def main():
    mp4_path = os.path.join('episodes', 'making_of_pixel.mp4')
    os.makedirs('episodes', exist_ok=True)
    c1, c2 = 'kah', 'scopey'

    print("=== Making Of: Pixel Art Edition v2 ===", flush=True)

    # Pre-compute shots
    total_lines = len(DIALOGUE)
    shots = [_pick_shot(i, DIALOGUE[i]['character'], total_lines, DIALOGUE)
             for i in range(total_lines)]
    for i, (d, s) in enumerate(zip(DIALOGUE, shots)):
        who = 'Kah' if d['character'] == 1 else 'Scopey'
        print(f"  [{s:>22}] {who}: {d['text'][:50]}...", flush=True)

    # TTS
    lines = []
    for di, d in enumerate(DIALOGUE):
        print(f"  TTS {di+1}/{len(DIALOGUE)}", flush=True)
        audio = synth_tts_elevenlabs(d['text'], d['character'], 'kah', 'scopey')
        if not audio:
            continue
        with wave.open(audio, 'r') as w:
            dur = w.getnframes() / float(w.getframerate())
        lines.append({
            'char': d['character'], 'text': d['text'],
            'speaker': 'Kah' if d['character'] == 1 else 'Scopey',
            'audio': audio, 'duration': dur,
            'mouth_cues': get_mouth_cues(audio),
            'shot': shots[di],
        })

    # Combined WAV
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

    total_dur = sum(l['duration'] for l in lines) + GAP_SECS * (len(lines) - 1)

    # Render frames to temp BMP files, then encode
    import tempfile, shutil
    tmp_dir = tempfile.mkdtemp(prefix='molting_frames_')
    print(f"  Temp frames: {tmp_dir}", flush=True)

    fnum = 0
    ep_time = 0.0
    for li, line in enumerate(lines):
        n_frames = max(1, int(line['duration'] * FPS))
        print(f"  Render {li+1}/{len(lines)} ({n_frames}f) [{line['shot']}]", end='', flush=True)
        for f in range(n_frames):
            t = f / FPS
            shape = get_mouth_shape_at(line['mouth_cues'], t)
            data = render_frame(fnum, c1, c2, line['speaker'], line['text'],
                                line['char'], shape, "Making of THE MOLTING",
                                ep_time + t, total_dur, shot=line['shot'])
            frame_img = Image.frombytes('RGB', (WIDTH, HEIGHT), data)
            frame_img.save(os.path.join(tmp_dir, f'frame_{fnum:06d}.jpg'), quality=90)
            fnum += 1
            if f % 50 == 0:
                print(f" {f}", end='', flush=True)
        print(" done", flush=True)
        ep_time += line['duration']
        if li < len(lines) - 1:
            next_shot = lines[li + 1]['shot'] if li + 1 < len(lines) else 'WIDE'
            for gf in range(GAP_FRAMES):
                data = render_frame(fnum, c1, c2, '', '', 0, 'X',
                                    "Making of THE MOLTING", ep_time + gf/FPS,
                                    total_dur, shot=next_shot)
                frame_img = Image.frombytes('RGB', (WIDTH, HEIGHT), data)
                frame_img.save(os.path.join(tmp_dir, f'frame_{fnum:06d}.jpg'), quality=90)
                fnum += 1
            ep_time += GAP_SECS

    print(f"  {fnum} frames rendered. Encoding...", flush=True)

    cmd = [FFMPEG, '-y',
           '-framerate', str(FPS),
           '-i', os.path.join(tmp_dir, 'frame_%06d.jpg'),
           '-i', wav_path, '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '128k', '-shortest', mp4_path]

    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)

    # Cleanup
    shutil.rmtree(tmp_dir, ignore_errors=True)
    try:
        os.remove(wav_path)
    except:
        pass

    if os.path.exists(mp4_path):
        mb = os.path.getsize(mp4_path) / (1024 * 1024)
        print(f"\nDone! {mp4_path} ({mb:.1f} MB, ~{total_dur:.0f}s)", flush=True)


if __name__ == '__main__':
    main()
