"""Procedural animated characters drawn with PIL.
Each character is a distinct design with animated mouth, eyes, body sway.
Drop-in replacement for static character images.
"""
import math
from PIL import Image, ImageDraw, ImageFont

# Character color palettes
PALETTES = {
    'kah': {
        'skin': (45, 35, 55),
        'hair': (220, 170, 55),   # gold
        'suit': (30, 25, 45),
        'shirt': (180, 50, 80),
        'accent': (255, 200, 60),
        'eyes': (220, 170, 55),
        'glow': (255, 200, 60, 40),
    },
    'scopey': {
        'skin': (40, 45, 55),
        'hair': (100, 200, 255),  # cyan
        'suit': (20, 25, 40),
        'shirt': (0, 180, 200),
        'accent': (0, 240, 255),
        'eyes': (0, 240, 255),
        'glow': (0, 240, 255, 40),
    },
    'jim': {
        'skin': (55, 40, 35),
        'hair': (255, 100, 50),   # orange/red
        'suit': (40, 25, 20),
        'shirt': (200, 80, 40),
        'accent': (255, 120, 60),
        'eyes': (255, 140, 60),
        'glow': (255, 120, 60, 40),
    },
    'raj': {
        'skin': (50, 40, 45),
        'hair': (180, 80, 220),   # purple
        'suit': (30, 20, 35),
        'shirt': (140, 50, 180),
        'accent': (185, 80, 255),
        'eyes': (185, 80, 255),
        'glow': (185, 80, 255, 40),
    },
}

def lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))

def draw_character(char_name, width, height, frame=0, mouth_shape='X', is_talking=False, facing='front'):
    """Draw a procedural character. Returns PIL Image (RGBA)."""
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    pal = PALETTES.get(char_name, PALETTES['scopey'])
    cx = width // 2
    
    # Animation values
    breathe = math.sin(frame * 0.05) * 3  # gentle sway
    blink = (frame % 90) < 3  # blink every ~3.75s at 24fps
    talk_bounce = math.sin(frame * 0.3) * 4 if is_talking else 0
    idle_sway = math.sin(frame * 0.02) * 2
    
    # Scale factor based on canvas size
    s = min(width, height) / 720
    
    # === BODY/TORSO ===
    body_top = int(height * 0.45 + breathe)
    body_w = int(180 * s)
    
    # Suit jacket
    jacket_points = [
        (cx - body_w, body_top),
        (cx + body_w, body_top),
        (cx + body_w + int(20*s), height),
        (cx - body_w - int(20*s), height),
    ]
    draw.polygon(jacket_points, fill=pal['suit'])
    
    # Suit lapels (V shape)
    lapel_w = int(40 * s)
    draw.polygon([
        (cx - lapel_w, body_top),
        (cx, body_top + int(120*s)),
        (cx + lapel_w, body_top),
    ], fill=pal['shirt'])
    
    # Collar / tie area
    tie_w = int(15 * s)
    draw.polygon([
        (cx - tie_w, body_top + int(10*s)),
        (cx, body_top + int(80*s)),
        (cx + tie_w, body_top + int(10*s)),
    ], fill=pal['accent'])
    
    # Shoulders (rounded)
    shoulder_r = int(50 * s)
    draw.ellipse([cx - body_w - shoulder_r, body_top - shoulder_r//2, 
                  cx - body_w + shoulder_r, body_top + shoulder_r], fill=pal['suit'])
    draw.ellipse([cx + body_w - shoulder_r, body_top - shoulder_r//2,
                  cx + body_w + shoulder_r, body_top + shoulder_r], fill=pal['suit'])
    
    # === NECK ===
    neck_w = int(35 * s)
    neck_h = int(40 * s)
    draw.rectangle([cx - neck_w, body_top - neck_h, cx + neck_w, body_top + int(10*s)], fill=pal['skin'])
    
    # === HEAD ===
    head_cy = int(height * 0.28 + breathe + talk_bounce)
    head_rx = int(100 * s)  # horizontal radius
    head_ry = int(120 * s)  # vertical radius
    
    # Head shape (oval)
    draw.ellipse([cx - head_rx, head_cy - head_ry, cx + head_rx, head_cy + head_ry], fill=pal['skin'])
    
    # === HAIR ===
    hair_style = {'kah': 'slick', 'scopey': 'messy', 'jim': 'spiky', 'raj': 'wavy'}.get(char_name, 'messy')
    
    if hair_style == 'slick':
        # Slicked back CEO hair
        draw.ellipse([cx - head_rx - int(5*s), head_cy - head_ry - int(15*s),
                      cx + head_rx + int(5*s), head_cy - int(20*s)], fill=pal['hair'])
        # Side parts
        draw.arc([cx - head_rx - int(10*s), head_cy - head_ry - int(10*s),
                  cx + head_rx + int(10*s), head_cy + int(20*s)], 200, 340, fill=pal['hair'], width=int(12*s))
    elif hair_style == 'messy':
        # Messy engineer hair with random tufts
        for i in range(8):
            angle = -140 + i * 35
            rad = math.radians(angle)
            tx = cx + int(math.cos(rad) * (head_rx + 10*s))
            ty = head_cy + int(math.sin(rad) * (head_ry + 5*s))
            tuft_h = int((20 + (i % 3) * 15) * s)
            draw.ellipse([tx - int(15*s), ty - tuft_h, tx + int(15*s), ty + int(5*s)], fill=pal['hair'])
        draw.ellipse([cx - head_rx - int(3*s), head_cy - head_ry - int(20*s),
                      cx + head_rx + int(3*s), head_cy - int(30*s)], fill=pal['hair'])
    elif hair_style == 'spiky':
        # Spiky sales energy hair
        for i in range(12):
            angle = -160 + i * 28
            rad = math.radians(angle)
            base_x = cx + int(math.cos(rad) * head_rx)
            base_y = head_cy + int(math.sin(rad) * head_ry)
            spike_len = int((25 + (i % 4) * 10) * s)
            tip_x = cx + int(math.cos(rad) * (head_rx + spike_len))
            tip_y = head_cy + int(math.sin(rad) * (head_ry + spike_len))
            draw.polygon([
                (base_x - int(8*s), base_y),
                (tip_x, tip_y),
                (base_x + int(8*s), base_y),
            ], fill=pal['hair'])
    elif hair_style == 'wavy':
        # Wavy product guru hair
        for i in range(10):
            angle = -150 + i * 30
            rad = math.radians(angle)
            wave_off = math.sin(i * 0.8 + frame * 0.03) * 5 * s
            bx = cx + int(math.cos(rad) * (head_rx + 5*s + wave_off))
            by = head_cy + int(math.sin(rad) * (head_ry + 5*s))
            draw.ellipse([int(bx - 18*s), int(by - 20*s), int(bx + 18*s), int(by + 5*s)], fill=pal['hair'])
    
    # === EYES ===
    eye_y = head_cy - int(15 * s)
    eye_spacing = int(45 * s)
    eye_w = int(22 * s)
    eye_h = int(3 * s) if blink else int(28 * s)
    
    for side in [-1, 1]:
        ex = cx + side * eye_spacing
        # Eye white
        draw.ellipse([ex - eye_w, eye_y - eye_h, ex + eye_w, eye_y + eye_h], fill=(220, 220, 230))
        if not blink:
            # Iris
            iris_r = int(14 * s)
            # Look direction based on talking
            look_x = int(side * 3 * s) if is_talking else 0
            draw.ellipse([ex + look_x - iris_r, eye_y - iris_r, 
                         ex + look_x + iris_r, eye_y + iris_r], fill=pal['eyes'])
            # Pupil
            pupil_r = int(7 * s)
            draw.ellipse([ex + look_x - pupil_r, eye_y - pupil_r,
                         ex + look_x + pupil_r, eye_y + pupil_r], fill=(10, 10, 15))
            # Highlight
            hl_r = int(4 * s)
            draw.ellipse([ex + look_x - iris_r//2 - hl_r, eye_y - iris_r//2 - hl_r,
                         ex + look_x - iris_r//2 + hl_r, eye_y - iris_r//2 + hl_r], fill=(255, 255, 255))
    
    # Eyebrows
    brow_y = eye_y - int(35 * s)
    brow_w = int(30 * s)
    brow_raise = int(-5 * s) if is_talking else 0
    for side in [-1, 1]:
        bx = cx + side * eye_spacing
        draw.line([(bx - brow_w, brow_y + brow_raise), (bx + brow_w, brow_y + brow_raise - int(5*s*side))],
                  fill=pal['hair'], width=max(1, int(5*s)))
    
    # === NOSE ===
    nose_y = head_cy + int(15 * s)
    nose_w = int(8 * s)
    draw.polygon([
        (cx, nose_y - int(15*s)),
        (cx - nose_w, nose_y),
        (cx + nose_w, nose_y),
    ], fill=lerp_color(pal['skin'], (0,0,0), 0.15))
    
    # === MOUTH ===
    mouth_y = head_cy + int(50 * s)
    mouth_w = int(35 * s)
    mouth_h = int(5 * s)
    
    if mouth_shape == 'X' or mouth_shape is None:
        # Closed/neutral
        draw.line([(cx - mouth_w, mouth_y), (cx + mouth_w, mouth_y)],
                  fill=lerp_color(pal['skin'], (0,0,0), 0.3), width=max(1, int(3*s)))
    elif mouth_shape == 'A':
        # Small open (short vowels: "pat")
        draw.ellipse([cx - int(15*s), mouth_y - int(8*s), cx + int(15*s), mouth_y + int(12*s)],
                     fill=(60, 20, 30))
        draw.arc([cx - int(15*s), mouth_y - int(8*s), cx + int(15*s), mouth_y + int(12*s)],
                 0, 180, fill=(200, 100, 100), width=max(1, int(2*s)))
    elif mouth_shape == 'B':
        # Closed consonants: "mat", "bat"
        draw.line([(cx - mouth_w, mouth_y), (cx + mouth_w, mouth_y)],
                  fill=(80, 30, 40), width=max(1, int(4*s)))
    elif mouth_shape == 'C':
        # Open (long vowels: "oh")
        draw.ellipse([cx - int(20*s), mouth_y - int(15*s), cx + int(20*s), mouth_y + int(18*s)],
                     fill=(50, 15, 25))
        # Teeth hint
        draw.rectangle([cx - int(12*s), mouth_y - int(12*s), cx + int(12*s), mouth_y - int(5*s)],
                       fill=(220, 220, 220))
    elif mouth_shape == 'D':
        # Wide open ("ah")
        draw.ellipse([cx - int(25*s), mouth_y - int(18*s), cx + int(25*s), mouth_y + int(22*s)],
                     fill=(40, 12, 20))
        draw.rectangle([cx - int(15*s), mouth_y - int(15*s), cx + int(15*s), mouth_y - int(6*s)],
                       fill=(220, 220, 220))
        # Tongue
        draw.ellipse([cx - int(12*s), mouth_y + int(5*s), cx + int(12*s), mouth_y + int(18*s)],
                     fill=(180, 80, 80))
    elif mouth_shape == 'E':
        # Wide ("ee")
        draw.ellipse([cx - int(30*s), mouth_y - int(8*s), cx + int(30*s), mouth_y + int(10*s)],
                     fill=(50, 15, 25))
        draw.rectangle([cx - int(20*s), mouth_y - int(6*s), cx + int(20*s), mouth_y - int(1*s)],
                       fill=(220, 220, 220))
    elif mouth_shape == 'F':
        # "F"/"V" (teeth on lip)
        draw.line([(cx - mouth_w, mouth_y), (cx + mouth_w, mouth_y)],
                  fill=(80, 30, 40), width=max(1, int(3*s)))
        draw.rectangle([cx - int(15*s), mouth_y - int(6*s), cx + int(15*s), mouth_y],
                       fill=(220, 220, 220))
    elif mouth_shape in ('G', 'H'):
        # "G"/"H" — open relaxed
        draw.ellipse([cx - int(18*s), mouth_y - int(12*s), cx + int(18*s), mouth_y + int(15*s)],
                     fill=(45, 12, 22))
    
    # === NEON GLOW OUTLINE (character accent color) ===
    # Subtle glow around the head
    glow_img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_img)
    glow_r = int(8 * s)
    glow_color = pal['glow']
    glow_draw.ellipse([cx - head_rx - glow_r, head_cy - head_ry - glow_r,
                       cx + head_rx + glow_r, head_cy + head_ry + glow_r],
                      fill=glow_color)
    # Composite glow behind character
    result = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    result.paste(glow_img, (0, 0))
    result = Image.alpha_composite(result, img)
    
    return result


def draw_character_half(char_name, frame=0, mouth_shape='X', is_talking=False):
    """Draw character at half-screen size (640x720)."""
    return draw_character(char_name, 640, 720, frame, mouth_shape, is_talking)


def draw_character_full(char_name, frame=0, mouth_shape='X', is_talking=False):
    """Draw character at full size (720x720)."""
    return draw_character(char_name, 720, 720, frame, mouth_shape, is_talking)


if __name__ == '__main__':
    # Test: render all 4 characters with different mouth shapes
    import os
    os.makedirs('test_chars', exist_ok=True)
    
    for name in ['kah', 'scopey', 'jim', 'raj']:
        for shape in ['X', 'A', 'C', 'D', 'E']:
            img = draw_character(name, 400, 600, frame=0, mouth_shape=shape, is_talking=(shape != 'X'))
            # Composite on dark background
            bg = Image.new('RGBA', (400, 600), (15, 12, 18, 255))
            bg = Image.alpha_composite(bg, img)
            bg.convert('RGB').save(f'test_chars/{name}_{shape}.png')
    
    # Render animation test (30 frames of scopey talking)
    frames = []
    shapes = ['X', 'A', 'B', 'C', 'D', 'C', 'A', 'E', 'F', 'D', 'C', 'B', 'A', 'X']
    for f in range(30):
        shape = shapes[f % len(shapes)]
        img = draw_character('scopey', 400, 600, frame=f, mouth_shape=shape, is_talking=True)
        bg = Image.new('RGBA', (400, 600), (15, 12, 18, 255))
        bg = Image.alpha_composite(bg, img)
        frames.append(bg.convert('RGB'))
    
    # Save as GIF
    frames[0].save('test_chars/scopey_talking.gif', save_all=True, append_images=frames[1:],
                   duration=42, loop=0)
    
    print(f"Test renders saved to test_chars/")
    print(f"Characters: kah, scopey, jim, raj")
    print(f"Each with mouth shapes: X, A, C, D, E")
    print(f"Plus: scopey_talking.gif (30 frame animation)")
