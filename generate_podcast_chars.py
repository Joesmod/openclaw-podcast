"""
Generate high-quality podcast character sprites using PIL.
Two detailed cartoon characters in a modern illustration style.
More detail, shading, proper proportions — not stick figures.
"""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math

W, H = 400, 500  # Larger sprites for better detail

MOUTHS = {
    'A': {'open': 0, 'wide': 0},
    'B': {'open': 5, 'wide': 12},
    'C': {'open': 12, 'wide': 18},
    'D': {'open': 20, 'wide': 24},
    'E': {'open': 8, 'wide': 20},
    'F': {'open': 3, 'wide': 8},
}

def draw_gradient_circle(draw, center, radius, color_inner, color_outer, img):
    """Draw a gradient-filled circle."""
    cx, cy = center
    for r in range(radius, 0, -1):
        t = r / radius
        c = tuple(int(color_outer[i] * t + color_inner[i] * (1-t)) for i in range(3))
        draw.ellipse([(cx-r, cy-r), (cx+r, cy+r)], fill=c)


def draw_character(char_type, mouth_key):
    """
    char_type: 'host' or 'guest'
    """
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    if char_type == 'host':
        skin = (215, 180, 145)
        skin_dark = (185, 150, 115)
        skin_light = (235, 200, 165)
        hair_color = (50, 35, 25)
        shirt_color = (35, 35, 40)
        shirt_light = (55, 55, 62)
        eye_color = (65, 90, 50)
        lip_color = (160, 90, 80)
        beard_color = (65, 48, 35)
        has_beard = True
        hair_style = 'short'
    else:
        skin = (195, 155, 125)
        skin_dark = (165, 125, 95)
        skin_light = (220, 180, 150)
        hair_color = (25, 25, 30)
        shirt_color = (60, 25, 30)
        shirt_light = (85, 40, 45)
        eye_color = (55, 35, 20)
        lip_color = (145, 80, 70)
        beard_color = None
        has_beard = False
        hair_style = 'medium'
    
    cx = W // 2
    mouth = MOUTHS[mouth_key]
    
    # === BODY / SHOULDERS ===
    body_top = 310
    
    # Neck
    draw.rectangle([(cx - 22, 270), (cx + 22, body_top + 10)], fill=skin)
    draw.rectangle([(cx - 5, 275), (cx + 22, body_top + 10)], fill=skin_dark)
    
    # Shoulders - rounded
    draw.ellipse([(40, body_top - 10), (W - 40, body_top + 130)], fill=shirt_color)
    draw.rectangle([(60, body_top + 40), (W - 60, H)], fill=shirt_color)
    
    # Shirt details - collar
    draw.polygon([(cx - 30, body_top), (cx, body_top + 35), (cx + 30, body_top)], fill=skin_dark)
    # V-neck line
    draw.line([(cx - 28, body_top + 2), (cx, body_top + 33)], fill=(25, 25, 30), width=2)
    draw.line([(cx + 28, body_top + 2), (cx, body_top + 33)], fill=(25, 25, 30), width=2)
    
    # Shirt wrinkles
    draw.line([(cx - 40, body_top + 50), (cx - 25, body_top + 120)], fill=shirt_light, width=1)
    draw.line([(cx + 40, body_top + 50), (cx + 25, body_top + 120)], fill=shirt_light, width=1)
    draw.line([(cx, body_top + 45), (cx + 5, body_top + 100)], fill=shirt_light, width=1)
    
    # === HEAD ===
    head_cx, head_cy = cx, 160
    head_rx, head_ry = 75, 90
    
    # Head shadow (slightly offset)
    draw.ellipse([(head_cx - head_rx + 3, head_cy - head_ry + 3),
                  (head_cx + head_rx + 3, head_cy + head_ry + 3)], fill=(0, 0, 0, 30))
    
    # Head base
    draw.ellipse([(head_cx - head_rx, head_cy - head_ry),
                  (head_cx + head_rx, head_cy + head_ry)], fill=skin)
    
    # Face shading (right side darker)
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    shade_draw = ImageDraw.Draw(shade)
    shade_draw.ellipse([(head_cx - 10, head_cy - head_ry + 5),
                        (head_cx + head_rx - 5, head_cy + head_ry - 5)], fill=(*skin_dark, 70))
    img = Image.alpha_composite(img, shade)
    draw = ImageDraw.Draw(img)
    
    # Highlight (left side lighter)
    hl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    hl_draw = ImageDraw.Draw(hl)
    hl_draw.ellipse([(head_cx - head_rx + 10, head_cy - head_ry + 15),
                     (head_cx - 10, head_cy + 20)], fill=(*skin_light, 50))
    img = Image.alpha_composite(img, hl)
    draw = ImageDraw.Draw(img)
    
    # === EARS ===
    for ex in [head_cx - head_rx - 5, head_cx + head_rx - 12]:
        draw.ellipse([(ex, head_cy - 10), (ex + 18, head_cy + 22)], fill=skin)
        draw.ellipse([(ex + 4, head_cy - 4), (ex + 14, head_cy + 16)], fill=skin_dark)
    
    # === HAIR ===
    if hair_style == 'short':
        # Buzzcut - thin layer on top
        draw.ellipse([(head_cx - head_rx + 2, head_cy - head_ry - 5),
                      (head_cx + head_rx - 2, head_cy - 20)], fill=hair_color)
        # Fade on sides
        for i in range(10):
            alpha = int(150 * (1 - i/10))
            side_shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(side_shade)
            sd.ellipse([(head_cx - head_rx + i, head_cy - head_ry + 10 + i*2),
                        (head_cx - head_rx + 15, head_cy + i*4)], fill=(*hair_color, alpha))
            sd.ellipse([(head_cx + head_rx - 15, head_cy - head_ry + 10 + i*2),
                        (head_cx + head_rx - i, head_cy + i*4)], fill=(*hair_color, alpha))
            img = Image.alpha_composite(img, side_shade)
        draw = ImageDraw.Draw(img)
    else:
        # Medium messy hair
        draw.ellipse([(head_cx - head_rx - 5, head_cy - head_ry - 15),
                      (head_cx + head_rx + 5, head_cy - 10)], fill=hair_color)
        # Hair tufts
        for dx, dy, s in [(-50, -85, 22), (-25, -95, 20), (0, -98, 22), (25, -92, 20), (45, -82, 18)]:
            draw.ellipse([(head_cx + dx - s, head_cy + dy - s),
                          (head_cx + dx + s, head_cy + dy + s)], fill=hair_color)
        # Side hair
        draw.ellipse([(head_cx - head_rx - 8, head_cy - 50),
                      (head_cx - head_rx + 15, head_cy + 10)], fill=hair_color)
        draw.ellipse([(head_cx + head_rx - 15, head_cy - 50),
                      (head_cx + head_rx + 8, head_cy + 10)], fill=hair_color)
    
    # === EYEBROWS ===
    brow_y = head_cy - 30
    draw.line([(head_cx - 42, brow_y + 3), (head_cx - 15, brow_y - 2)], fill=hair_color, width=4)
    draw.line([(head_cx + 15, brow_y - 2), (head_cx + 42, brow_y + 3)], fill=hair_color, width=4)
    
    # === EYES ===
    eye_y = head_cy - 12
    for is_right, ex in enumerate([head_cx - 28, head_cx + 12]):
        # Eye white
        draw.ellipse([(ex, eye_y), (ex + 26, eye_y + 16)], fill=(245, 245, 245))
        # Iris
        ix = ex + 9
        draw.ellipse([(ix, eye_y + 2), (ix + 12, eye_y + 14)], fill=eye_color)
        # Pupil
        draw.ellipse([(ix + 3, eye_y + 4), (ix + 9, eye_y + 12)], fill=(10, 10, 10))
        # Highlight
        draw.ellipse([(ix + 5, eye_y + 3), (ix + 9, eye_y + 7)], fill=(255, 255, 255))
        # Upper eyelid
        draw.arc([(ex - 1, eye_y - 3), (ex + 27, eye_y + 17)], 180, 360, fill=skin_dark, width=3)
        # Lower lash line
        draw.arc([(ex, eye_y + 2), (ex + 26, eye_y + 18)], 0, 180, fill=skin_dark, width=1)
    
    # === NOSE ===
    nose_y = head_cy + 15
    draw.line([(head_cx + 2, nose_y - 8), (head_cx - 2, nose_y + 5)], fill=skin_dark, width=2)
    draw.ellipse([(head_cx - 8, nose_y + 2), (head_cx + 8, nose_y + 12)], fill=skin_dark)
    # Nostril highlights
    draw.ellipse([(head_cx - 5, nose_y + 5), (head_cx - 1, nose_y + 9)], fill=(*[c - 15 for c in skin_dark],))
    draw.ellipse([(head_cx + 1, nose_y + 5), (head_cx + 5, nose_y + 9)], fill=(*[c - 15 for c in skin_dark],))
    
    # === BEARD ===
    if has_beard and beard_color:
        beard = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(beard)
        # Jaw beard
        bd.ellipse([(head_cx - 50, head_cy + 10), (head_cx + 50, head_cy + head_ry + 5)],
                   fill=(*beard_color, 100))
        # Chin
        bd.ellipse([(head_cx - 35, head_cy + 30), (head_cx + 35, head_cy + head_ry + 8)],
                   fill=(*beard_color, 130))
        # Mustache area
        bd.ellipse([(head_cx - 25, head_cy + 20), (head_cx + 25, head_cy + 45)],
                   fill=(*beard_color, 90))
        img = Image.alpha_composite(img, beard)
        draw = ImageDraw.Draw(img)
    
    # === MOUTH ===
    mouth_y = head_cy + 40
    mo = mouth['open']
    mw = mouth['wide']
    
    if mo == 0:
        # Closed mouth - slight line
        draw.line([(head_cx - 15, mouth_y), (head_cx + 15, mouth_y)], fill=lip_color, width=3)
        # Slight smile curve
        draw.arc([(head_cx - 15, mouth_y - 5), (head_cx + 15, mouth_y + 8)], 10, 170, fill=lip_color, width=2)
    else:
        # Open mouth
        # Outer lips
        draw.ellipse([(head_cx - mw - 2, mouth_y - mo//2 - 2),
                      (head_cx + mw + 2, mouth_y + mo//2 + 2)], fill=lip_color)
        # Inner mouth (dark)
        draw.ellipse([(head_cx - mw, mouth_y - mo//2),
                      (head_cx + mw, mouth_y + mo//2)], fill=(50, 20, 20))
        # Teeth (top)
        if mo > 8:
            teeth_h = min(6, mo // 3)
            draw.rectangle([(head_cx - mw + 4, mouth_y - mo//2 + 1),
                           (head_cx + mw - 4, mouth_y - mo//2 + teeth_h)], fill=(240, 235, 230))
        # Tongue
        if mo > 15:
            draw.ellipse([(head_cx - 8, mouth_y), (head_cx + 8, mouth_y + mo//2 - 2)], fill=(180, 80, 80))
    
    # === CHEEK BLUSH ===
    blush = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse([(head_cx - 55, head_cy + 15), (head_cx - 30, head_cy + 32)], fill=(220, 150, 140, 40))
    bd.ellipse([(head_cx + 30, head_cy + 15), (head_cx + 55, head_cy + 32)], fill=(220, 150, 140, 40))
    img = Image.alpha_composite(img, blush)
    
    return img


# Generate all sprites
for char_name, char_type in [('char1', 'host'), ('char2', 'guest')]:
    out_dir = f'sprites/{char_name}'
    os.makedirs(out_dir, exist_ok=True)
    for mouth_key in MOUTHS:
        sprite = draw_character(char_type, mouth_key)
        path = f'{out_dir}/mouth_{mouth_key}.png'
        sprite.save(path)
        print(f"Saved {path}", flush=True)

print("Done! High-quality podcast characters generated.", flush=True)
