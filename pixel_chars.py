"""
Retro pixel art character renderer for animated podcast system.
Gumbo aesthetic — dark noir, burnt orange accents, teal highlights. 64x64, CRT effects.
"""

import numpy as np
from PIL import Image, ImageFilter, ImageDraw
import os
import math

# ─── Gumbo Palette ───────────────────────────────────────────────────
# Gumbo brand: blue, white, black. Clean, modern, bold.
# Format: (R, G, B, A)
PAL = {
    # Backgrounds / darks — true black
    'void':         (5, 5, 8, 255),
    'dark_purple':  (10, 12, 18, 255),
    'mid_purple':   (20, 25, 35, 255),
    # Skin tones
    'skin_light':   (235, 200, 170, 255),
    'skin_mid':     (210, 170, 135, 255),
    'skin_warm':    (185, 140, 105, 255),
    'skin_deep':    (155, 105, 70, 255),
    'skin_shadow':  (130, 80, 50, 255),
    # Primary accent: Gumbo blue
    'neon_cyan':    (60, 130, 240, 255),     # bright Gumbo blue
    'cyan_mid':     (45, 100, 200, 255),     # mid blue
    'cyan_dark':    (30, 65, 140, 255),      # dark blue
    # Secondary accents — lighter blue / white
    'neon_pink':    (100, 160, 255, 255),    # light blue
    'hot_magenta':  (80, 145, 250, 255),     # vivid blue
    'neon_orange':  (60, 130, 240, 255),     # Gumbo blue (mapped from orange)
    'orange_mid':   (45, 100, 200, 255),
    'gold':         (60, 130, 240, 255),     # map gold → blue
    'gold_dark':    (35, 80, 170, 255),
    'amber':        (50, 115, 220, 255),
    # Tertiary — lighter blue / ice
    'neon_purple':  (90, 155, 255, 255),     # ice blue
    'purple_mid':   (65, 120, 220, 255),     # mid ice blue
    'purple_dark':  (40, 80, 160, 255),      # deep blue
    # Hair
    'hair_black':   (8, 8, 12, 255),
    'hair_dark':    (15, 18, 25, 255),
    'hair_brown':   (60, 45, 30, 255),
    'hair_ginger':  (160, 85, 35, 255),
    'hair_blond':   (200, 180, 115, 255),
    # Suit / clothing — black
    'suit_dark':    (12, 12, 18, 255),
    'suit_mid':     (25, 28, 38, 255),
    'suit_highlight': (45, 48, 60, 255),
    'shirt_white':  (230, 235, 245, 255),
    'tie_red':      (60, 130, 240, 255),     # blue tie
    # Mouth / eyes
    'white':        (255, 255, 255, 255),
    'eye_white':    (240, 242, 248, 255),
    'iris_dark':    (15, 20, 35, 255),
    'pupil':        (5, 5, 10, 255),
    'mouth_dark':   (40, 15, 15, 255),
    'mouth_inside': (80, 25, 25, 255),
    'teeth':        (235, 238, 245, 255),
    'lip':          (150, 65, 55, 255),
    'tongue':       (175, 80, 65, 255),
    # Glasses — blue frames
    'glass_frame':  (60, 130, 240, 255),
    'glass_lens':   (15, 35, 80, 180),
    # Transparent
    'clear':        (0, 0, 0, 0),
}

def _c(name):
    """Get palette color as tuple."""
    return PAL[name]

# ─── Character Definitions ───────────────────────────────────────────

CHARACTER_DEFS = {
    'kah': {
        'role': 'CEO',
        'skin': 'skin_mid',
        'skin_shadow': 'skin_warm',
        'hair_color': 'hair_dark',
        'hair_highlight': 'gold_dark',
        'hair_style': 'slicked',      # slicked back, professional
        'suit_color': 'suit_dark',
        'suit_accent': 'neon_orange',  # burnt orange accent
        'shirt': 'shirt_white',
        'tie': 'neon_orange',
        'tie_accent': 'orange_mid',
        'iris': 'hair_brown',
        'accessory': 'none',
        'accent_glow': 'neon_orange',
        'shoulder_width': 26,
        'jaw_width': 20,
    },
    'scopey': {
        'role': 'Engineer',
        'skin': 'skin_light',
        'skin_shadow': 'skin_mid',
        'hair_color': 'hair_black',
        'hair_highlight': 'purple_dark',  # teal highlights
        'hair_style': 'messy',        # messy/spiky, hacker vibe
        'suit_color': 'suit_dark',
        'suit_accent': 'neon_purple',  # teal accent
        'shirt': 'purple_dark',
        'tie': 'neon_purple',
        'tie_accent': 'purple_mid',
        'iris': 'purple_mid',          # teal eyes
        'accessory': 'glasses',
        'accent_glow': 'neon_purple',
        'shoulder_width': 24,
        'jaw_width': 18,
    },
    'jim': {
        'role': 'Sales',
        'skin': 'skin_light',
        'skin_shadow': 'skin_mid',
        'hair_color': 'hair_ginger',
        'hair_highlight': 'neon_orange',
        'hair_style': 'pompadour',    # big confident hair
        'suit_color': 'suit_dark',
        'suit_accent': 'neon_orange',  # burnt orange
        'shirt': 'shirt_white',
        'tie': 'neon_orange',
        'tie_accent': 'orange_mid',
        'iris': 'hair_brown',
        'accessory': 'none',
        'accent_glow': 'neon_orange',
        'shoulder_width': 28,
        'jaw_width': 22,
        'big_smile': True,
    },
    'raj': {
        'role': 'Product',
        'skin': 'skin_deep',
        'skin_shadow': 'skin_shadow',
        'hair_color': 'hair_black',
        'hair_highlight': 'cyan_dark',  # dark orange highlight
        'hair_style': 'neat',         # neat short hair
        'suit_color': 'suit_dark',
        'suit_accent': 'neon_cyan',    # burnt orange accent
        'shirt': 'cyan_dark',
        'tie': 'neon_cyan',
        'tie_accent': 'cyan_mid',
        'iris': 'hair_dark',
        'accessory': 'beard',
        'accent_glow': 'neon_cyan',
        'shoulder_width': 26,
        'jaw_width': 21,
    },
}

# ─── Pixel Drawing Helpers ───────────────────────────────────────────

def _put(buf, x, y, color):
    """Set pixel if in bounds."""
    if 0 <= x < 64 and 0 <= y < 64:
        buf[y, x] = color

def _fill_rect(buf, x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(64, x + w), min(64, y + h)
    buf[y0:y1, x0:x1] = color

def _fill_ellipse(buf, cx, cy, rx, ry, color):
    """Fill an axis-aligned ellipse."""
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if rx > 0 and ry > 0:
                if (dx * dx) / (rx * rx) + (dy * dy) / (ry * ry) <= 1.0:
                    _put(buf, cx + dx, cy + dy, color)

def _fill_circle(buf, cx, cy, r, color):
    _fill_ellipse(buf, cx, cy, r, r, color)

def _hline(buf, x, y, length, color):
    for i in range(length):
        _put(buf, x + i, y, color)

def _vline(buf, x, y, length, color):
    for i in range(length):
        _put(buf, x, y + i, color)

# ─── Mouth Shapes ────────────────────────────────────────────────────

def _draw_mouth(buf, cx, cy, shape, char_def):
    """Draw mouth shape at center position. Mouth area is roughly 10x6 px."""
    dark = _c('mouth_dark')
    inside = _c('mouth_inside')
    teeth_c = _c('teeth')
    lip_c = _c('lip')
    tongue_c = _c('tongue')
    skin = _c(char_def['skin'])

    if shape == 'X' or shape == 'B':
        # Closed mouth — horizontal line with slight lip color
        _hline(buf, cx - 4, cy, 9, lip_c)
        _hline(buf, cx - 3, cy + 1, 7, dark)
        # slight shadow below
        _hline(buf, cx - 3, cy + 1, 7, lip_c)

    elif shape == 'A':
        # Small opening
        _hline(buf, cx - 3, cy - 1, 7, lip_c)
        _hline(buf, cx - 2, cy, 5, dark)
        _hline(buf, cx - 2, cy, 5, inside)
        _hline(buf, cx - 3, cy + 1, 7, lip_c)

    elif shape == 'C':
        # Round O shape
        _fill_ellipse(buf, cx, cy, 3, 3, dark)
        _fill_ellipse(buf, cx, cy, 2, 2, inside)
        # top lip
        _hline(buf, cx - 3, cy - 3, 7, lip_c)
        _hline(buf, cx - 2, cy - 2, 5, lip_c)
        # bottom lip
        _hline(buf, cx - 3, cy + 3, 7, lip_c)
        _hline(buf, cx - 2, cy + 2, 5, lip_c)

    elif shape == 'D':
        # Big open mouth
        _fill_ellipse(buf, cx, cy, 4, 4, dark)
        _fill_ellipse(buf, cx, cy, 3, 3, inside)
        # teeth at top
        _hline(buf, cx - 3, cy - 2, 7, teeth_c)
        _hline(buf, cx - 2, cy - 1, 5, teeth_c)
        # tongue hint at bottom
        _fill_ellipse(buf, cx, cy + 2, 2, 1, tongue_c)
        # lips
        _hline(buf, cx - 4, cy - 4, 9, lip_c)
        _hline(buf, cx - 4, cy + 4, 9, lip_c)

    elif shape == 'E':
        # Wide mouth (like big grin)
        _fill_rect(buf, cx - 5, cy - 1, 11, 4, dark)
        _fill_rect(buf, cx - 4, cy, 9, 2, inside)
        # teeth top row
        _hline(buf, cx - 4, cy - 1, 9, teeth_c)
        _hline(buf, cx - 5, cy - 2, 11, lip_c)
        _hline(buf, cx - 5, cy + 3, 11, lip_c)

    elif shape == 'F':
        # Teeth visible (like 'f'/'v' sound)
        _hline(buf, cx - 4, cy - 1, 9, lip_c)
        _hline(buf, cx - 3, cy, 7, teeth_c)
        _hline(buf, cx - 3, cy + 1, 7, inside)
        _hline(buf, cx - 4, cy + 2, 9, lip_c)
        # individual teeth marks
        for tx in range(cx - 3, cx + 4, 2):
            _put(buf, tx, cy, dark)

    elif shape in ('G', 'H'):
        # Medium open
        _fill_ellipse(buf, cx, cy, 3, 2, dark)
        _fill_ellipse(buf, cx, cy, 2, 1, inside)
        _hline(buf, cx - 3, cy - 2, 7, lip_c)
        _hline(buf, cx - 3, cy + 2, 7, lip_c)
        # small teeth hint
        _hline(buf, cx - 2, cy - 1, 5, teeth_c)

# ─── Eye Drawing ─────────────────────────────────────────────────────

def _draw_eyes(buf, cx, cy, char_def, is_blinking, look_dir=0):
    """Draw a pair of eyes. cx is face center, cy is eye-line y."""
    eye_white = _c('eye_white')
    iris = _c(char_def['iris'])
    pupil = _c('pupil')
    skin = _c(char_def['skin'])
    shadow = _c(char_def['skin_shadow'])

    eye_spacing = 7  # distance from center to each eye center
    eye_rx, eye_ry = 4, 3

    for side in (-1, 1):
        ex = cx + side * eye_spacing

        if is_blinking:
            # Blink: just a horizontal line
            _hline(buf, ex - eye_rx, cy, eye_rx * 2 + 1, shadow)
            _hline(buf, ex - eye_rx + 1, cy + 1, eye_rx * 2 - 1, skin)
        else:
            # Eye white
            _fill_ellipse(buf, ex, cy, eye_rx, eye_ry, eye_white)
            # Upper eyelid shadow
            _hline(buf, ex - eye_rx + 1, cy - eye_ry, eye_rx * 2 - 1, shadow)
            # Iris (4x4 ish)
            iris_x = ex + look_dir
            _fill_circle(buf, iris_x, cy, 2, iris)
            # Pupil
            _put(buf, iris_x, cy, pupil)
            _put(buf, iris_x + 1, cy, pupil)
            _put(buf, iris_x, cy + 1, pupil)
            # Highlight
            _put(buf, iris_x - 1, cy - 1, _c('white'))

    # Glasses for scopey
    if char_def.get('accessory') == 'glasses':
        frame = _c('glass_frame')
        lens = _c('glass_lens')
        for side in (-1, 1):
            ex = cx + side * eye_spacing
            # Lens area (slightly larger than eye)
            rx, ry = eye_rx + 1, eye_ry + 1
            # Draw frame outline
            for angle_i in range(60):
                a = angle_i * 2 * math.pi / 60
                px = int(round(ex + rx * math.cos(a)))
                py = int(round(cy + ry * math.sin(a)))
                _put(buf, px, py, frame)
            # Subtle lens tint
            if not is_blinking:
                for dy in range(-ry + 1, ry):
                    for dx in range(-rx + 1, rx):
                        if (dx*dx)/(rx*rx) + (dy*dy)/(ry*ry) <= 0.85:
                            px, py = ex + dx, cy + dy
                            if 0 <= px < 64 and 0 <= py < 64:
                                # blend lens over existing
                                existing = tuple(buf[py, px])
                                alpha = 0.15
                                blended = tuple(int(existing[c] * (1 - alpha) + lens[c] * alpha) for c in range(3)) + (255,)
                                buf[py, px] = blended
        # Bridge
        _hline(buf, cx - 2, cy - 1, 5, frame)
        # Temple arms (going to sides)
        for side in (-1, 1):
            ex = cx + side * eye_spacing
            arm_x = ex + side * (eye_rx + 2)
            _hline(buf, min(arm_x, ex + side * (eye_rx + 1)), cy, abs(arm_x - ex - side * eye_rx) + 1, frame)


# ─── Hair Styles ─────────────────────────────────────────────────────

def _draw_hair(buf, cx, top_y, char_def):
    hair = _c(char_def['hair_color'])
    highlight = _c(char_def['hair_highlight'])
    style = char_def['hair_style']

    if style == 'slicked':
        # Slicked back professional hair
        _fill_ellipse(buf, cx, top_y + 5, 14, 8, hair)
        # Top contour
        _fill_ellipse(buf, cx, top_y + 2, 12, 5, hair)
        # Highlight streaks
        for i in range(3):
            _hline(buf, cx - 6 + i * 4, top_y + 2 + i, 3, highlight)
        # Clean sides
        _fill_rect(buf, cx - 14, top_y + 8, 4, 8, hair)
        _fill_rect(buf, cx + 11, top_y + 8, 4, 8, hair)

    elif style == 'messy':
        # Messy/spiky hacker hair
        _fill_ellipse(buf, cx, top_y + 6, 14, 9, hair)
        # Spikes on top
        spike_positions = [-8, -4, -1, 3, 6, 10]
        for i, sx in enumerate(spike_positions):
            spike_h = 4 + (i % 3) * 2
            for sy in range(spike_h):
                w = max(1, 3 - sy)
                _fill_rect(buf, cx + sx - w // 2, top_y + 1 - sy, w, 1, hair)
                if sy < 2:
                    _put(buf, cx + sx, top_y - sy, highlight)
        # Side tufts
        _fill_rect(buf, cx - 15, top_y + 6, 4, 10, hair)
        _fill_rect(buf, cx + 12, top_y + 6, 4, 10, hair)

    elif style == 'pompadour':
        # Big pompadour — sales confidence
        _fill_ellipse(buf, cx, top_y + 7, 14, 9, hair)
        # The big poof on top
        _fill_ellipse(buf, cx + 2, top_y, 10, 6, hair)
        _fill_ellipse(buf, cx + 3, top_y - 2, 8, 4, hair)
        # Highlight on the wave
        _fill_ellipse(buf, cx + 3, top_y - 1, 6, 2, highlight)
        # Sides swept back
        _fill_rect(buf, cx - 15, top_y + 7, 5, 10, hair)
        _fill_rect(buf, cx + 11, top_y + 7, 5, 10, hair)

    elif style == 'neat':
        # Neat short hair
        _fill_ellipse(buf, cx, top_y + 5, 14, 8, hair)
        _fill_ellipse(buf, cx, top_y + 3, 13, 6, hair)
        # Clean part line
        _hline(buf, cx - 4, top_y + 1, 2, highlight)
        _hline(buf, cx - 3, top_y + 2, 3, highlight)
        # Tight sides
        _fill_rect(buf, cx - 14, top_y + 7, 3, 9, hair)
        _fill_rect(buf, cx + 12, top_y + 7, 3, 9, hair)


# ─── Beard ───────────────────────────────────────────────────────────

def _draw_beard(buf, cx, jaw_y, char_def):
    if char_def.get('accessory') != 'beard':
        return
    skin_shadow = _c(char_def['skin_shadow'])
    beard_color = _c(char_def['hair_color'])
    # Stubble / short beard along jaw and chin
    jaw_w = char_def['jaw_width'] // 2
    for dy in range(0, 6):
        width = jaw_w - dy
        if width < 2:
            break
        for dx in range(-width, width + 1):
            px, py = cx + dx, jaw_y + dy
            if 0 <= px < 64 and 0 <= py < 64:
                # Stipple pattern for beard texture
                if (px + py) % 2 == 0 or (px * 3 + py * 7) % 5 == 0:
                    _put(buf, px, py, beard_color)
                elif (px + py) % 3 == 0:
                    _put(buf, px, py, skin_shadow)
    # Chin beard thicker
    _fill_ellipse(buf, cx, jaw_y + 4, 4, 3, beard_color)


# ─── Eyebrows ────────────────────────────────────────────────────────

def _draw_eyebrows(buf, cx, eye_y, char_def):
    color = _c(char_def['hair_color'])
    eye_spacing = 7
    brow_y = eye_y - 5

    for side in (-1, 1):
        ex = cx + side * eye_spacing
        # Thick angular brow
        _hline(buf, ex - 4, brow_y, 8, color)
        _hline(buf, ex - 3, brow_y - 1, 6, color)
        # Slight arch
        _put(buf, ex + side * 3, brow_y - 1, color)


# ─── Main Sprite Builder ─────────────────────────────────────────────

def build_sprite(char_name, frame=0, mouth_shape='X', is_talking=False):
    """Build a 64x64 RGBA numpy array for the character."""
    char_def = CHARACTER_DEFS[char_name]
    buf = np.zeros((64, 64, 4), dtype=np.uint8)
    # Fill with void
    buf[:, :] = _c('void')

    cx = 32  # center x

    # Animation offsets
    is_blinking = False
    blink_cycle = frame % 120
    if 100 <= blink_cycle <= 103:
        is_blinking = True

    # Talk bounce
    y_offset = 0
    if is_talking:
        y_offset = -1 if (frame % 6) < 3 else 0
    else:
        # Idle breathe
        breathe = math.sin(frame * 0.05) * 0.8
        y_offset = int(round(breathe))

    # ─── Layout constants ───
    head_cy = 22 + y_offset
    eye_y = head_cy - 1
    mouth_y = head_cy + 8
    jaw_y = head_cy + 12
    neck_y = head_cy + 14
    shoulder_y = neck_y + 4
    hair_top = head_cy - 15

    skin = _c(char_def['skin'])
    skin_shadow = _c(char_def['skin_shadow'])
    suit = _c(char_def['suit_color'])
    suit_accent = _c(char_def['suit_accent'])
    shirt = _c(char_def['shirt'])
    tie_c = _c(char_def['tie'])
    tie_accent = _c(char_def['tie_accent'])

    shoulder_w = char_def['shoulder_width']
    jaw_w = char_def['jaw_width']

    # ─── Shoulders / Suit ───
    # Suit body — trapezoid from shoulders down to bottom
    for dy in range(0, 64 - shoulder_y):
        y = shoulder_y + dy
        # Widen slightly as we go down
        w = shoulder_w + dy // 3
        half_w = min(w // 2, 31)
        _fill_rect(buf, cx - half_w, y, half_w * 2, 1, suit)
        # Lapel highlights
        if dy < 12:
            _put(buf, cx - half_w + 2, y, suit_accent)
            _put(buf, cx + half_w - 2, y, suit_accent)

    # Shirt V
    for dy in range(0, min(16, 64 - shoulder_y)):
        y = shoulder_y + dy
        v_width = max(1, 5 - dy // 3)
        _fill_rect(buf, cx - v_width, y, v_width * 2, 1, shirt)

    # Tie
    for dy in range(2, min(18, 64 - shoulder_y)):
        y = shoulder_y + dy
        tw = max(1, 3 - dy // 6)
        tc = tie_c if (dy // 3) % 2 == 0 else tie_accent
        _fill_rect(buf, cx - tw // 2, y, tw, 1, tc)

    # Suit shoulder accent line
    _hline(buf, cx - shoulder_w // 2, shoulder_y, shoulder_w, suit_accent)

    # ─── Neck ───
    _fill_rect(buf, cx - 4, neck_y, 8, shoulder_y - neck_y + 1, skin)
    # Neck shadow
    _fill_rect(buf, cx - 3, neck_y, 6, 2, skin_shadow)

    # ─── Head shape (ellipse) ───
    head_rx, head_ry = 13, 14
    _fill_ellipse(buf, cx, head_cy, head_rx, head_ry, skin)

    # Jaw definition
    jaw_half = jaw_w // 2
    for dy in range(0, 5):
        w = jaw_half - dy
        y = jaw_y + dy - 2
        if w > 0:
            _hline(buf, cx - w, y, w * 2, skin)
    # Shadow under jaw
    _hline(buf, cx - jaw_half + 2, jaw_y + 2, jaw_w - 4, skin_shadow)

    # Nose (subtle)
    nose_y = head_cy + 3
    _put(buf, cx - 1, nose_y, skin_shadow)
    _put(buf, cx, nose_y, skin_shadow)
    _put(buf, cx + 1, nose_y + 1, skin_shadow)
    _put(buf, cx - 1, nose_y + 1, skin_shadow)
    # Nose bridge highlight
    _put(buf, cx, nose_y - 1, _c('white') if False else skin)

    # Cheek shadows
    _fill_ellipse(buf, cx - 9, head_cy + 3, 2, 3, skin_shadow)
    _fill_ellipse(buf, cx + 9, head_cy + 3, 2, 3, skin_shadow)

    # ─── Ears ───
    for side in (-1, 1):
        ear_x = cx + side * (head_rx - 1)
        _fill_ellipse(buf, ear_x, eye_y + 2, 2, 3, skin)
        _put(buf, ear_x, eye_y + 2, skin_shadow)

    # ─── Hair (drawn over head) ───
    _draw_hair(buf, cx, hair_top, char_def)

    # ─── Eyes ───
    _draw_eyes(buf, cx, eye_y, char_def, is_blinking)

    # ─── Eyebrows ───
    _draw_eyebrows(buf, cx, eye_y, char_def)

    # ─── Mouth ───
    _draw_mouth(buf, cx, mouth_y, mouth_shape, char_def)

    # ─── Beard (after mouth so it frames it) ───
    _draw_beard(buf, cx, jaw_y, char_def)

    # ─── Accent glow pixels (character signature color sparks) ───
    glow_c = _c(char_def['accent_glow'])
    np.random.seed(frame // 8 + hash(char_name) % 10000)
    for _ in range(5):
        gx = np.random.randint(2, 62)
        gy = np.random.randint(2, 62)
        if buf[gy, gx, 3] > 0 and tuple(buf[gy, gx]) == _c('void'):
            _put(buf, gx, gy, glow_c[:3] + (60,))

    return buf


# ─── CRT Post-Processing ─────────────────────────────────────────────

def apply_crt_effects(img):
    """Apply CRT scanlines, vignette, and glow to a PIL Image."""
    w, h = img.size
    arr = np.array(img, dtype=np.float32)

    # ─── Scanlines ───
    for y in range(h):
        if y % 3 == 0:
            arr[y, :, :3] *= 0.7
        elif y % 3 == 1:
            arr[y, :, :3] *= 0.92

    # ─── CRT curvature vignette ───
    cy, cx = h / 2, w / 2
    max_dist = math.sqrt(cx * cx + cy * cy)
    # Create vignette map
    ys = np.arange(h).reshape(-1, 1)
    xs = np.arange(w).reshape(1, -1)
    dist = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
    vignette = 1.0 - 0.4 * (dist / max_dist) ** 1.8
    vignette = np.clip(vignette, 0.3, 1.0)
    arr[:, :, 0] *= vignette
    arr[:, :, 1] *= vignette
    arr[:, :, 2] *= vignette

    arr = np.clip(arr, 0, 255).astype(np.uint8)
    result = Image.fromarray(arr, 'RGBA')

    # ─── Glow / bloom ───
    # Extract bright pixels
    bright = arr.copy().astype(np.float32)
    # Threshold: only keep bright stuff
    luminance = 0.299 * bright[:,:,0] + 0.587 * bright[:,:,1] + 0.114 * bright[:,:,2]
    mask = luminance < 150
    bright[mask] = 0
    bright_img = Image.fromarray(bright.astype(np.uint8), 'RGBA')
    # Blur it
    glow = bright_img.filter(ImageFilter.GaussianBlur(radius=max(3, w // 80)))
    # Composite at low opacity
    glow_arr = np.array(glow, dtype=np.float32)
    result_arr = np.array(result, dtype=np.float32)
    blended = result_arr.copy()
    blended[:,:,:3] = np.clip(result_arr[:,:,:3] + glow_arr[:,:,:3] * 0.25, 0, 255)
    result = Image.fromarray(blended.astype(np.uint8), 'RGBA')

    return result


# ─── Public API ──────────────────────────────────────────────────────

def draw_character(char_name, width, height, frame=0, mouth_shape='X', is_talking=False):
    """
    Draw a character sprite and return a PIL Image (RGBA).
    The 64x64 sprite is scaled to width x height with nearest neighbor,
    then CRT post-processing is applied.
    """
    char_name = char_name.lower()
    if char_name not in CHARACTER_DEFS:
        raise ValueError(f"Unknown character: {char_name}. Available: {list(CHARACTER_DEFS.keys())}")

    sprite = build_sprite(char_name, frame=frame, mouth_shape=mouth_shape, is_talking=is_talking)
    img = Image.fromarray(sprite, 'RGBA')

    # Scale up with nearest neighbor
    scaled = img.resize((width, height), Image.NEAREST)

    # Apply CRT effects
    result = apply_crt_effects(scaled)

    return result


def get_available_characters():
    return list(CHARACTER_DEFS.keys())


def get_mouth_shapes():
    return ['X', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']


# ─── Render Test ─────────────────────────────────────────────────────

def run_render_test():
    """Generate test PNGs and a talking GIF."""
    test_dir = os.path.join(os.path.dirname(__file__), 'test_pixel')
    os.makedirs(test_dir, exist_ok=True)

    print("Rendering test images...")
    chars = get_available_characters()
    test_shapes = ['X', 'C', 'D']

    for char_name in chars:
        for shape in test_shapes:
            img = draw_character(char_name, 500, 700, frame=50, mouth_shape=shape, is_talking=(shape != 'X'))
            path = os.path.join(test_dir, f'{char_name}_{shape}.png')
            img.save(path)
            print(f"  Saved {path}")

    # GIF: scopey talking, cycling mouth shapes
    print("Rendering talking GIF...")
    mouth_cycle = ['X', 'X', 'A', 'C', 'D', 'E', 'D', 'C', 'G', 'A',
                   'X', 'B', 'F', 'D', 'E', 'D', 'C', 'A', 'G', 'H',
                   'X', 'A', 'D', 'E', 'F', 'E', 'D', 'C', 'A', 'X',
                   'B', 'C', 'D', 'E', 'D', 'G', 'H', 'A', 'X', 'X']
    frames = []
    for i in range(40):
        shape = mouth_cycle[i % len(mouth_cycle)]
        is_talk = shape not in ('X', 'B')
        img = draw_character('scopey', 500, 700, frame=i * 3, mouth_shape=shape, is_talking=is_talk)
        # Convert to RGB for GIF (no alpha)
        rgb = Image.new('RGB', img.size, (10, 5, 20))
        rgb.paste(img, mask=img.split()[3])
        frames.append(rgb)

    gif_path = os.path.join(test_dir, 'scopey_talking.gif')
    frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                   duration=80, loop=0, optimize=False)
    print(f"  Saved {gif_path}")
    print("Done!")


if __name__ == '__main__':
    run_render_test()
