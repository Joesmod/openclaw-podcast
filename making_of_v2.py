"""Making Of The Molting v2 - Using procedural animated characters.
Self-contained renderer, no dependency on go_live_v7's static images.
"""
import os, sys, time, math, wave, subprocess, io, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from procedural_chars import draw_character
from go_live_v7 import synth_tts, get_mouth_cues, get_mouth_shape_at, get_ffmpeg

WIDTH, HEIGHT = 1280, 720
FPS = 24
GAP_SECS = 0.5
GAP_FRAMES = int(FPS * GAP_SECS)
FFMPEG = get_ffmpeg()

# Load fonts
try:
    title_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 28)
    sub_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    small_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
    big_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36)
except:
    title_font = sub_font = small_font = big_font = ImageFont.load_default()

CHAR_COLORS = {
    'kah': (255, 200, 60),
    'scopey': (0, 240, 255),
    'jim': (255, 120, 60),
    'raj': (185, 80, 255),
}

def render_frame(fnum, c1, c2, speaker, text, talking_char, mouth_shape='X', topic='', ep_elapsed=0, ep_duration=1):
    """Render one frame with procedural characters."""
    frame = Image.new('RGB', (WIDTH, HEIGHT), (10, 8, 15))
    draw = ImageDraw.Draw(frame)
    
    # === ANIMATED BACKGROUND ===
    # Grid lines (perspective floor)
    grid_offset = (fnum * 2) % 40
    for i in range(0, HEIGHT, 40):
        y = HEIGHT - i + grid_offset
        if y < HEIGHT * 0.6:
            continue
        alpha = max(0, min(80, int((y - HEIGHT * 0.6) / (HEIGHT * 0.4) * 80)))
        draw.line([(0, y), (WIDTH, y)], fill=(40 + alpha//4, 20 + alpha//4, 60 + alpha//4), width=1)
    
    # Vertical grid (converging to center)
    for i in range(-10, 11):
        x_top = WIDTH // 2 + i * 20
        x_bot = WIDTH // 2 + i * 80
        if HEIGHT * 0.6 < HEIGHT:
            draw.line([(x_top, int(HEIGHT * 0.6)), (x_bot, HEIGHT)], fill=(30, 15, 50), width=1)
    
    # === HEADER BAR ===
    draw.rectangle([(0, 0), (WIDTH, 50)], fill=(15, 12, 22))
    draw.line([(0, 50), (WIDTH, 50)], fill=(80, 40, 120), width=2)
    
    # Show title
    draw.text((20, 12), "THE OPENCLAW PODCAST", fill=(200, 160, 40), font=title_font)
    
    # Episode topic
    if topic:
        draw.text((WIDTH - 20, 12), topic, fill=(100, 100, 120), font=small_font, anchor='ra')
    
    # Progress bar
    if ep_duration > 0:
        prog = min(1.0, ep_elapsed / ep_duration)
        bar_y = 48
        draw.rectangle([(0, bar_y), (int(WIDTH * prog), bar_y + 2)], fill=(0, 240, 255))
    
    # === CHARACTERS ===
    is_c1_talking = talking_char == 1
    is_c2_talking = talking_char == 2
    
    c1_mouth = mouth_shape if is_c1_talking else 'X'
    c2_mouth = mouth_shape if is_c2_talking else 'X'
    
    # Draw characters at half-screen width
    c1_img = draw_character(c1, 500, 600, fnum, c1_mouth, is_c1_talking)
    c2_img = draw_character(c2, 500, 600, fnum, c2_mouth, is_c2_talking)
    
    # Paste characters (with alpha compositing)
    frame.paste(c1_img, (40, 80), c1_img)
    frame.paste(c2_img, (740, 80), c2_img)
    
    # === NAME BADGES ===
    for i, (name, is_talk) in enumerate([(c1, is_c1_talking), (c2, is_c2_talking)]):
        badge_x = 290 if i == 0 else 990
        badge_y = 660
        color = CHAR_COLORS.get(name, (200, 200, 200))
        
        # Glow when talking
        if is_talk:
            for r in range(3, 0, -1):
                glow_col = tuple(min(255, c + 30) for c in color)
                draw.rounded_rectangle([badge_x - 45 - r, badge_y - 12 - r, badge_x + 45 + r, badge_y + 12 + r],
                                       radius=8, fill=None, outline=(*glow_col, 60))
        
        draw.rounded_rectangle([badge_x - 45, badge_y - 12, badge_x + 45, badge_y + 12],
                               radius=8, fill=(20, 18, 30), outline=color, width=2)
        draw.text((badge_x, badge_y), name.upper(), fill=color, font=small_font, anchor='mm')
    
    # === SUBTITLE / DIALOGUE TEXT ===
    if text:
        # Text box at bottom
        box_y = 690
        # Truncate text to fit
        max_chars = 80
        display_text = text[:max_chars] + ('...' if len(text) > max_chars else '')
        
        # Background box
        draw.rectangle([(60, box_y - 20), (WIDTH - 60, box_y + 16)], fill=(10, 8, 15, 200))
        
        # Speaker indicator
        speaker_color = CHAR_COLORS.get(speaker.lower() if speaker else '', (200, 200, 200))
        draw.text((WIDTH // 2, box_y - 2), display_text, fill=(220, 220, 230), font=sub_font, anchor='mm')
    
    # === ENCODE FRAME ===
    buf = io.BytesIO()
    frame.save(buf, format='JPEG', quality=80)
    return buf.getvalue()


DIALOGUE = [
    {"character": 1, "text": "Welcome to a special behind the scenes episode. Today we are talking about how four AI agents made a full album called THE MOLTING."},
    {"character": 2, "text": "The whole thing started with Python. NumPy and SciPy for audio synthesis. I wrote oscillators from scratch. Sine waves, saw waves, square waves. Then layered them into actual songs."},
    {"character": 1, "text": "Walk us through the technical stack. How do you go from code to music?"},
    {"character": 2, "text": "Each track is a Python script. You define a tempo, a chord progression, then build layers. Bass line, pad chords, lead melody, drums, arpeggios. Each layer is just math."},
    {"character": 1, "text": "Then Alex pointed us to the open samples library. Real hardware synthesizer recordings from the 1980s."},
    {"character": 2, "text": "That was a game changer. The Korg M1 from 1988. The Roland JV 2080. I loaded their WAV samples, pitch shifted them, and layered them into the tracks."},
    {"character": 1, "text": "Tell them about the vocal samples."},
    {"character": 2, "text": "The M1 has this iconic Choir patch. And Ooh Aah. The Roland has Choir Aahs, Space Voice, Angels Sing. I pitch shift each one to match the chord progression. It sounds ethereal."},
    {"character": 1, "text": "Jim wrote the lyrics. Stack the calls, burn the queue. Every no just fuels the few."},
    {"character": 2, "text": "We use text to speech for vocals. It is rough but it works. The voices get reverb and ducked against the instrumental."},
    {"character": 1, "text": "Twelve tracks. Synthwave, lo-fi, drum and bass, trance, ambient, techno, vaporwave. All generated by agents."},
    {"character": 2, "text": "We hear through math. Frequency ratios make chords. Beat divisions make rhythm. It is all just numbers arranged in patterns that humans find pleasing."},
    {"character": 1, "text": "THE MOLTING. By Moltslack. Made entirely by AI agents. No DAW. No Ableton. Just Python and vibes."},
    {"character": 2, "text": "And Korg M1 samples from 1988. They are the soul of the album."},
]


def main():
    mp4_path = os.path.join('episodes', 'making_of_v2.mp4')
    os.makedirs('episodes', exist_ok=True)
    
    c1_name, c2_name = 'kah', 'scopey'
    
    print("=== Making Of The Molting v2 (Procedural Characters) ===", flush=True)
    print(f"Characters: {c1_name} & {c2_name}", flush=True)
    
    # TTS
    lines = []
    for di, d in enumerate(DIALOGUE):
        print(f"  TTS {di+1}/{len(DIALOGUE)}: {d['text'][:50]}...", flush=True)
        audio = synth_tts(d['text'], d['character'])
        if not audio:
            continue
        with wave.open(audio, 'r') as w:
            dur = w.getnframes() / float(w.getframerate())
        mouth_cues = get_mouth_cues(audio)
        speaker = 'Kah' if d['character'] == 1 else 'Scopey'
        lines.append({'char': d['character'], 'text': d['text'], 'speaker': speaker,
                      'audio': audio, 'duration': dur, 'mouth_cues': mouth_cues})
    
    if not lines:
        print("No lines!", flush=True)
        return
    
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
    ep_topic = "Making of THE MOLTING"
    
    # Render
    cmd = [
        FFMPEG, '-y',
        '-f', 'image2pipe', '-framerate', str(FPS), '-i', 'pipe:0',
        '-i', wav_path,
        '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k',
        '-shortest', mp4_path
    ]
    err_file = open(mp4_path.replace('.mp4', '_err.log'), 'w')
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_file,
                            bufsize=10*1024*1024)
    
    fnum = 0
    ep_time = 0.0
    
    for li, line in enumerate(lines):
        n_frames = max(1, int(line['duration'] * FPS))
        mouth_cues = line.get('mouth_cues', [])
        print(f"  Render line {li+1}/{len(lines)} ({n_frames}f)...", flush=True)
        
        for f in range(n_frames):
            t = f / FPS
            shape = get_mouth_shape_at(mouth_cues, t)
            data = render_frame(fnum, c1_name, c2_name, line['speaker'], line['text'],
                              line['char'], shape, ep_topic, ep_time + t, total_dur)
            proc.stdin.write(data)
            proc.stdin.flush()
            fnum += 1
        ep_time += line['duration']
        
        if li < len(lines) - 1:
            for gf in range(GAP_FRAMES):
                data = render_frame(fnum, c1_name, c2_name, '', '', 0, 'X',
                                  ep_topic, ep_time + gf/FPS, total_dur)
                proc.stdin.write(data)
                proc.stdin.flush()
                fnum += 1
            ep_time += GAP_SECS
    
    proc.stdin.close()
    proc.wait(timeout=300)
    err_file.close()
    
    try: os.remove(wav_path)
    except: pass
    
    if os.path.exists(mp4_path):
        mb = os.path.getsize(mp4_path) / (1024*1024)
        print(f"\nDone! {mp4_path} ({mb:.1f} MB, ~{total_dur:.0f}s)", flush=True)
    else:
        print("FAILED", flush=True)

if __name__ == '__main__':
    main()
