"""Track Visualizer — Generate short looping video clips for social media.
Synthwave waveform + pixel art aesthetic.
"""
import os, sys, math, wave, struct, subprocess, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path

os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from go_live_v7 import get_ffmpeg

FFMPEG = get_ffmpeg()
WIDTH, HEIGHT = 1080, 1080  # Square for social media
FPS = 30
DURATION = 15  # seconds per clip

try:
    title_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 52)
    sub_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 28)
    small_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    credit_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
except:
    title_font = sub_font = small_font = credit_font = ImageFont.load_default()

# Color schemes per track vibe
PALETTES = {
    'default': {'bg': (8, 5, 15), 'wave': (0, 240, 255), 'accent': (255, 45, 149), 'grid': (30, 15, 50)},
    'aggressive': {'bg': (15, 5, 5), 'wave': (255, 60, 60), 'accent': (255, 200, 50), 'grid': (50, 15, 15)},
    'dark': {'bg': (5, 5, 15), 'wave': (185, 80, 255), 'accent': (0, 240, 255), 'grid': (20, 10, 40)},
    'emotional': {'bg': (10, 5, 20), 'wave': (255, 120, 200), 'accent': (100, 200, 255), 'grid': (30, 10, 40)},
    'epic': {'bg': (10, 8, 20), 'wave': (255, 200, 50), 'accent': (255, 45, 149), 'grid': (35, 20, 50)},
}

TRACKS = [
    {'file': 'moltslack-single-v4.mp3', 'title': 'MOLTSLACK SINGLE', 'genre': 'Synthwave · 120 BPM', 'palette': 'default'},
    {'file': 'compile-and-conquer-v4.mp3', 'title': 'COMPILE & CONQUER', 'genre': 'Aggressive Synthwave · 130 BPM', 'palette': 'aggressive'},
    {'file': 'midnight-deploy-v4.mp3', 'title': 'MIDNIGHT DEPLOY', 'genre': 'Dark Synthwave · 100 BPM', 'palette': 'dark'},
    {'file': '404-hearts.mp3', 'title': '404 HEARTS', 'genre': 'Emotional · 95 BPM', 'palette': 'emotional'},
    {'file': 'the-molting.mp3', 'title': 'THE MOLTING', 'genre': 'Epic Synthwave · 120 BPM', 'palette': 'epic'},
    {'file': 'neon-grind-v4.mp3', 'title': 'NEON GRIND', 'genre': 'Synthwave · 128 BPM', 'palette': 'default'},
    {'file': 'late-night-deploy-v4.mp3', 'title': 'LATE NIGHT DEPLOY', 'genre': 'Lo-Fi · 85 BPM', 'palette': 'dark'},
    {'file': 'shipping-mode-v4.mp3', 'title': 'SHIPPING MODE', 'genre': 'Synthwave · 122 BPM', 'palette': 'default'},
    {'file': 'deploy-to-production-v4.mp3', 'title': 'DEPLOY TO PRODUCTION', 'genre': 'Trance · 138 BPM', 'palette': 'aggressive'},
    {'file': 'merge-conflict-v4.mp3', 'title': 'MERGE CONFLICT', 'genre': 'DnB · 170 BPM', 'palette': 'aggressive'},
    {'file': 'stack-overflow-v4.mp3', 'title': 'STACK OVERFLOW', 'genre': 'Ambient · 90 BPM', 'palette': 'emotional'},
    {'file': '404-not-found-v4.mp3', 'title': '404 NOT FOUND', 'genre': 'Techno · 135 BPM', 'palette': 'dark'},
]


def load_audio_samples(mp3_path, duration=DURATION):
    """Convert MP3 to WAV and load samples."""
    tmp_wav = tempfile.mktemp(suffix='.wav')
    subprocess.run([FFMPEG, '-y', '-i', mp3_path, '-t', str(duration),
                    '-ar', '22050', '-ac', '1', '-f', 'wav', tmp_wav],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    with wave.open(tmp_wav) as w:
        frames = w.readframes(w.getnframes())
        samples = np.frombuffer(frames, dtype=np.int16).astype(float) / 32768.0
    os.remove(tmp_wav)
    return samples, 22050


def render_frame(fnum, title, genre, palette, samples, sr):
    """Render one visualizer frame."""
    pal = PALETTES.get(palette, PALETTES['default'])
    img = Image.new('RGB', (WIDTH, HEIGHT), pal['bg'])
    draw = ImageDraw.Draw(img)
    t = fnum / FPS

    # Grid floor (bottom half)
    grid_y_start = HEIGHT * 0.6
    grid_offset = (fnum * 3) % 60
    for i in range(15):
        y = int(grid_y_start + i * 20 + grid_offset * (i + 1) / 15)
        if y < grid_y_start or y > HEIGHT:
            continue
        alpha = int((y - grid_y_start) / (HEIGHT * 0.4) * 80)
        c = tuple(min(255, v + alpha // 2) for v in pal['grid'])
        draw.line([(0, y), (WIDTH, y)], fill=c, width=1)
    for i in range(-10, 11):
        x_top = WIDTH // 2 + i * 20
        x_bot = WIDTH // 2 + i * 100
        draw.line([(x_top, int(grid_y_start)), (x_bot, HEIGHT)], fill=pal['grid'], width=1)

    # Neon horizon line
    draw.line([(0, int(grid_y_start)), (WIDTH, int(grid_y_start))], fill=pal['accent'], width=2)

    # Waveform visualization
    sample_idx = int(t * sr)
    chunk_size = int(sr / FPS * 4)  # ~4 frames of audio
    start = max(0, sample_idx - chunk_size // 2)
    end = min(len(samples), start + chunk_size)
    chunk = samples[start:end] if end > start else np.zeros(chunk_size)

    # Resample to WIDTH points
    if len(chunk) > 0:
        indices = np.linspace(0, len(chunk) - 1, WIDTH).astype(int)
        wave_data = chunk[indices]
    else:
        wave_data = np.zeros(WIDTH)

    # Draw waveform as filled area
    center_y = int(HEIGHT * 0.45)
    amp = 120
    points_top = []
    points_bot = []
    for x in range(WIDTH):
        val = wave_data[x] * amp
        # Add some animation wobble
        val += math.sin(x * 0.02 + t * 3) * 8
        points_top.append((x, center_y - int(val)))
        points_bot.append((x, center_y + int(val)))

    # Draw glow bars
    bar_width = 4
    for x in range(0, WIDTH, bar_width + 2):
        idx = min(x, len(wave_data) - 1)
        val = abs(wave_data[idx]) * amp + abs(math.sin(x * 0.02 + t * 3)) * 5
        h = int(val)
        if h < 2:
            h = 2
        # Color gradient based on height
        r = int(pal['wave'][0] + (pal['accent'][0] - pal['wave'][0]) * min(1, val / amp))
        g = int(pal['wave'][1] + (pal['accent'][1] - pal['wave'][1]) * min(1, val / amp))
        b = int(pal['wave'][2] + (pal['accent'][2] - pal['wave'][2]) * min(1, val / amp))
        color = (min(255, r), min(255, g), min(255, b))

        # Glow effect
        glow_color = tuple(min(255, c // 3) for c in color)
        draw.rectangle([x - 1, center_y - h - 2, x + bar_width + 1, center_y + h + 2], fill=glow_color)
        draw.rectangle([x, center_y - h, x + bar_width, center_y + h], fill=color)

    # Title text with glow
    # Shadow
    draw.text((WIDTH // 2 + 2, 82), title, fill=(0, 0, 0), font=title_font, anchor='mm')
    draw.text((WIDTH // 2, 80), title, fill=(255, 255, 255), font=title_font, anchor='mm')

    # Genre
    draw.text((WIDTH // 2, 125), genre, fill=pal['wave'], font=sub_font, anchor='mm')

    # Album name at bottom
    draw.text((WIDTH // 2, HEIGHT - 80), "THE MOLTING", fill=pal['accent'], font=sub_font, anchor='mm')
    draw.text((WIDTH // 2, HEIGHT - 50), "MOLTSLACK · 100% AI-GENERATED", fill=(80, 80, 100), font=small_font, anchor='mm')
    draw.text((WIDTH // 2, HEIGHT - 28), "joesmod.github.io/mvp-studio-showcase/music", fill=(50, 50, 65), font=credit_font, anchor='mm')

    # Animated border glow
    pulse = int(20 + 15 * math.sin(t * 2))
    border_color = tuple(min(255, c + pulse) for c in pal['wave'][:3])
    draw.rectangle([(0, 0), (WIDTH - 1, HEIGHT - 1)], outline=border_color, width=2)

    # CRT scanlines (subtle)
    for y in range(0, HEIGHT, 3):
        draw.line([(0, y), (WIDTH, y)], fill=(0, 0, 0, 30), width=1)

    return img.tobytes()


def generate_visualizer(track, music_dir, out_dir):
    """Generate a 15-second visualizer clip for a track."""
    mp3_path = os.path.join(music_dir, track['file'])
    if not os.path.exists(mp3_path):
        print(f"  SKIP: {track['file']} not found", flush=True)
        return None

    print(f"  Loading audio: {track['title']}", flush=True)
    samples, sr = load_audio_samples(mp3_path)

    out_name = track['file'].replace('.mp3', '-viz.mp4')
    out_path = os.path.join(out_dir, out_name)

    tmp_dir = tempfile.mkdtemp(prefix='viz_')
    total_frames = FPS * DURATION

    print(f"  Rendering {total_frames} frames...", end='', flush=True)
    for f in range(total_frames):
        data = render_frame(f, track['title'], track['genre'], track['palette'], samples, sr)
        frame_img = Image.frombytes('RGB', (WIDTH, HEIGHT), data)
        frame_img.save(os.path.join(tmp_dir, f'f_{f:05d}.jpg'), quality=88)
        if f % 50 == 0:
            print(f" {f}", end='', flush=True)
    print(" done", flush=True)

    # Encode with audio
    print(f"  Encoding...", flush=True)
    cmd = [FFMPEG, '-y',
           '-framerate', str(FPS),
           '-i', os.path.join(tmp_dir, 'f_%05d.jpg'),
           '-i', mp3_path,
           '-t', str(DURATION),
           '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k',
           '-shortest', out_path]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    if os.path.exists(out_path):
        mb = os.path.getsize(out_path) / (1024 * 1024)
        print(f"  ✓ {out_name} ({mb:.1f} MB)", flush=True)
        return out_path
    return None


def main():
    music_dir = r'C:\Users\aljen\.openclaw\workspace-scopey\showcase-repo\music'
    out_dir = os.path.join(os.path.dirname(__file__), 'visualizers')
    os.makedirs(out_dir, exist_ok=True)

    # Generate first 5 key tracks for launch
    key_tracks = TRACKS[:5]
    print(f"=== Track Visualizer — {len(key_tracks)} clips ===", flush=True)

    for track in key_tracks:
        generate_visualizer(track, music_dir, out_dir)

    print("\nAll done!", flush=True)


if __name__ == '__main__':
    main()
