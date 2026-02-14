"""Vector animated characters using Cairo (pycairo).
Smooth anti-aliased rendering with gradients, bezier curves, proper compositing.
"""
import math, cairo, io
import numpy as np
from PIL import Image

PALETTES = {
    'kah': {
        'skin': (0.75, 0.62, 0.52),
        'skin_shade': (0.60, 0.48, 0.40),
        'hair': (0.86, 0.67, 0.22),
        'hair_dark': (0.65, 0.48, 0.12),
        'suit': (0.12, 0.10, 0.18),
        'shirt': (0.85, 0.85, 0.88),
        'tie': (0.75, 0.20, 0.25),
        'accent': (1.0, 0.78, 0.24),
        'eyes_iris': (0.35, 0.55, 0.25),
        'glow': (1.0, 0.78, 0.24),
    },
    'scopey': {
        'skin': (0.72, 0.58, 0.48),
        'skin_shade': (0.58, 0.45, 0.38),
        'hair': (0.15, 0.15, 0.22),
        'hair_dark': (0.08, 0.08, 0.12),
        'suit': (0.10, 0.12, 0.18),
        'shirt': (0.20, 0.22, 0.30),
        'tie': (0.0, 0.75, 0.85),
        'accent': (0.0, 0.94, 1.0),
        'eyes_iris': (0.25, 0.60, 0.70),
        'glow': (0.0, 0.94, 1.0),
    },
    'jim': {
        'skin': (0.78, 0.60, 0.50),
        'skin_shade': (0.62, 0.46, 0.38),
        'hair': (0.65, 0.30, 0.10),
        'hair_dark': (0.45, 0.18, 0.05),
        'suit': (0.15, 0.10, 0.08),
        'shirt': (0.90, 0.88, 0.82),
        'tie': (0.85, 0.45, 0.15),
        'accent': (1.0, 0.47, 0.24),
        'eyes_iris': (0.40, 0.55, 0.30),
        'glow': (1.0, 0.47, 0.24),
    },
    'raj': {
        'skin': (0.55, 0.38, 0.28),
        'skin_shade': (0.42, 0.28, 0.20),
        'hair': (0.08, 0.06, 0.10),
        'hair_dark': (0.04, 0.03, 0.06),
        'suit': (0.12, 0.08, 0.15),
        'shirt': (0.88, 0.85, 0.90),
        'tie': (0.55, 0.20, 0.72),
        'accent': (0.73, 0.31, 1.0),
        'eyes_iris': (0.30, 0.22, 0.15),
        'glow': (0.73, 0.31, 1.0),
    },
}


def _draw_gradient_ellipse(ctx, cx, cy, rx, ry, color1, color2):
    """Draw an ellipse with radial gradient."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    pat = cairo.RadialGradient(0, -0.2, 0.1, 0, 0, 1.0)
    pat.add_color_stop_rgb(0, *color1)
    pat.add_color_stop_rgb(1, *color2)
    ctx.set_source(pat)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def _draw_hair_kah(ctx, cx, cy, rx, ry, pal, s):
    """CEO slicked back hair with volume."""
    ctx.save()
    # Main hair volume
    pat = cairo.LinearGradient(cx - rx, cy - ry, cx + rx, cy - ry * 0.3)
    pat.add_color_stop_rgb(0, *pal['hair_dark'])
    pat.add_color_stop_rgb(0.5, *pal['hair'])
    pat.add_color_stop_rgb(1, *pal['hair_dark'])
    ctx.set_source(pat)
    
    ctx.move_to(cx - rx * 1.05, cy - ry * 0.1)
    ctx.curve_to(cx - rx * 1.1, cy - ry * 0.8, cx - rx * 0.5, cy - ry * 1.25, cx, cy - ry * 1.3)
    ctx.curve_to(cx + rx * 0.5, cy - ry * 1.25, cx + rx * 1.1, cy - ry * 0.8, cx + rx * 1.05, cy - ry * 0.1)
    ctx.close_path()
    ctx.fill()
    
    # Hair shine
    ctx.set_source_rgba(*pal['hair'], 0.4)
    ctx.move_to(cx - rx * 0.3, cy - ry * 1.2)
    ctx.curve_to(cx, cy - ry * 1.35, cx + rx * 0.3, cy - ry * 1.2, cx + rx * 0.1, cy - ry * 0.9)
    ctx.curve_to(cx, cy - ry * 1.0, cx - rx * 0.2, cy - ry * 1.1, cx - rx * 0.3, cy - ry * 1.2)
    ctx.fill()
    ctx.restore()


def _draw_hair_scopey(ctx, cx, cy, rx, ry, pal, s):
    """Engineer slightly messy dark hair."""
    ctx.save()
    pat = cairo.LinearGradient(cx, cy - ry * 1.3, cx, cy)
    pat.add_color_stop_rgb(0, *pal['hair'])
    pat.add_color_stop_rgb(1, *pal['hair_dark'])
    ctx.set_source(pat)
    
    ctx.move_to(cx - rx * 1.08, cy - ry * 0.15)
    ctx.curve_to(cx - rx * 1.15, cy - ry * 0.9, cx - rx * 0.6, cy - ry * 1.3, cx - rx * 0.2, cy - ry * 1.35)
    # Messy top
    ctx.curve_to(cx - rx * 0.1, cy - ry * 1.42, cx + rx * 0.15, cy - ry * 1.38, cx + rx * 0.3, cy - ry * 1.32)
    ctx.curve_to(cx + rx * 0.6, cy - ry * 1.28, cx + rx * 1.15, cy - ry * 0.85, cx + rx * 1.08, cy - ry * 0.15)
    ctx.close_path()
    ctx.fill()
    ctx.restore()


def _draw_hair_jim(ctx, cx, cy, rx, ry, pal, s):
    """Sales guy styled hair."""
    ctx.save()
    pat = cairo.LinearGradient(cx - rx, cy - ry * 1.3, cx + rx, cy)
    pat.add_color_stop_rgb(0, *pal['hair'])
    pat.add_color_stop_rgb(1, *pal['hair_dark'])
    ctx.set_source(pat)
    
    # Swept to one side
    ctx.move_to(cx - rx * 1.1, cy - ry * 0.1)
    ctx.curve_to(cx - rx * 1.15, cy - ry * 0.9, cx - rx * 0.7, cy - ry * 1.3, cx, cy - ry * 1.35)
    ctx.curve_to(cx + rx * 0.8, cy - ry * 1.4, cx + rx * 1.2, cy - ry * 1.0, cx + rx * 1.15, cy - ry * 0.1)
    ctx.close_path()
    ctx.fill()
    
    # Highlight streak
    ctx.set_source_rgba(1, 1, 1, 0.08)
    ctx.move_to(cx - rx * 0.2, cy - ry * 1.3)
    ctx.curve_to(cx + rx * 0.2, cy - ry * 1.38, cx + rx * 0.6, cy - ry * 1.2, cx + rx * 0.5, cy - ry * 0.8)
    ctx.curve_to(cx + rx * 0.3, cy - ry * 1.0, cx, cy - ry * 1.25, cx - rx * 0.2, cy - ry * 1.3)
    ctx.fill()
    ctx.restore()


def _draw_hair_raj(ctx, cx, cy, rx, ry, pal, s):
    """Product guy wavy dark hair."""
    ctx.save()
    pat = cairo.LinearGradient(cx, cy - ry * 1.3, cx, cy)
    pat.add_color_stop_rgb(0, *pal['hair'])
    pat.add_color_stop_rgb(1, *pal['hair_dark'])
    ctx.set_source(pat)
    
    ctx.move_to(cx - rx * 1.1, cy - ry * 0.1)
    ctx.curve_to(cx - rx * 1.2, cy - ry * 1.0, cx - rx * 0.5, cy - ry * 1.4, cx, cy - ry * 1.38)
    ctx.curve_to(cx + rx * 0.5, cy - ry * 1.4, cx + rx * 1.2, cy - ry * 1.0, cx + rx * 1.1, cy - ry * 0.1)
    ctx.close_path()
    ctx.fill()
    
    # Volume on sides
    ctx.set_source_rgb(*pal['hair'])
    for side in [-1, 1]:
        ctx.move_to(cx + side * rx * 1.05, cy - ry * 0.1)
        ctx.curve_to(cx + side * rx * 1.2, cy - ry * 0.5, cx + side * rx * 1.15, cy + ry * 0.1, cx + side * rx * 0.95, cy + ry * 0.2)
        ctx.curve_to(cx + side * rx * 0.9, cy, cx + side * rx * 0.95, cy - ry * 0.3, cx + side * rx * 1.05, cy - ry * 0.1)
        ctx.fill()
    ctx.restore()


HAIR_FUNCS = {
    'kah': _draw_hair_kah,
    'scopey': _draw_hair_scopey,
    'jim': _draw_hair_jim,
    'raj': _draw_hair_raj,
}


def _draw_mouth(ctx, cx, cy, shape, s, pal):
    """Draw mouth shape with smooth curves."""
    mw = 28 * s  # mouth width
    
    if shape == 'X' or shape is None:
        # Neutral closed
        ctx.set_source_rgb(0.55, 0.35, 0.32)
        ctx.set_line_width(2 * s)
        ctx.move_to(cx - mw * 0.6, cy)
        ctx.curve_to(cx - mw * 0.3, cy + 2*s, cx + mw * 0.3, cy + 2*s, cx + mw * 0.6, cy)
        ctx.stroke()
    elif shape == 'A':
        # Small open
        _draw_gradient_ellipse(ctx, cx, cy + 2*s, mw * 0.4, 8*s, (0.25, 0.08, 0.10), (0.15, 0.04, 0.06))
        # Lip outline
        ctx.set_source_rgb(0.65, 0.38, 0.35)
        ctx.set_line_width(1.5 * s)
        ctx.save()
        ctx.translate(cx, cy + 2*s)
        ctx.scale(mw * 0.4, 8*s)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.stroke()
    elif shape == 'B':
        # Closed consonant
        ctx.set_source_rgb(0.55, 0.32, 0.30)
        ctx.set_line_width(2.5 * s)
        ctx.move_to(cx - mw * 0.65, cy)
        ctx.line_to(cx + mw * 0.65, cy)
        ctx.stroke()
    elif shape == 'C':
        # Round open "oh"
        _draw_gradient_ellipse(ctx, cx, cy + 3*s, mw * 0.45, 14*s, (0.2, 0.06, 0.08), (0.1, 0.03, 0.04))
        # Upper teeth
        ctx.set_source_rgba(0.92, 0.90, 0.88, 0.9)
        ctx.rectangle(cx - mw * 0.25, cy - 8*s, mw * 0.5, 6*s)
        ctx.fill()
    elif shape == 'D':
        # Wide open "ah"
        _draw_gradient_ellipse(ctx, cx, cy + 4*s, mw * 0.55, 18*s, (0.18, 0.05, 0.07), (0.08, 0.02, 0.03))
        # Teeth
        ctx.set_source_rgba(0.92, 0.90, 0.88, 0.9)
        ctx.rectangle(cx - mw * 0.3, cy - 10*s, mw * 0.6, 6*s)
        ctx.fill()
        # Tongue
        ctx.set_source_rgb(0.72, 0.35, 0.35)
        ctx.save()
        ctx.translate(cx, cy + 12*s)
        ctx.scale(mw * 0.35, 8*s)
        ctx.arc(0, 0, 1, 0, math.pi)
        ctx.restore()
        ctx.fill()
    elif shape == 'E':
        # Wide smile "ee"
        _draw_gradient_ellipse(ctx, cx, cy + 2*s, mw * 0.7, 10*s, (0.2, 0.06, 0.08), (0.1, 0.03, 0.04))
        ctx.set_source_rgba(0.92, 0.90, 0.88, 0.9)
        ctx.rectangle(cx - mw * 0.45, cy - 5*s, mw * 0.9, 5*s)
        ctx.fill()
    elif shape == 'F':
        # F/V teeth on lip
        ctx.set_source_rgb(0.55, 0.32, 0.30)
        ctx.set_line_width(2 * s)
        ctx.move_to(cx - mw * 0.6, cy + 2*s)
        ctx.line_to(cx + mw * 0.6, cy + 2*s)
        ctx.stroke()
        ctx.set_source_rgba(0.92, 0.90, 0.88, 0.85)
        ctx.rectangle(cx - mw * 0.3, cy - 4*s, mw * 0.6, 5*s)
        ctx.fill()
    elif shape in ('G', 'H'):
        _draw_gradient_ellipse(ctx, cx, cy + 3*s, mw * 0.5, 12*s, (0.2, 0.06, 0.08), (0.1, 0.03, 0.04))


def draw_character(char_name, width, height, frame=0, mouth_shape='X', is_talking=False):
    """Draw character with Cairo. Returns PIL Image (RGBA)."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surface)
    
    # Anti-aliasing
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    
    pal = PALETTES.get(char_name, PALETTES['scopey'])
    cx = width / 2
    s = min(width, height) / 700
    
    # Animation
    breathe = math.sin(frame * 0.05) * 2 * s
    talk_bounce = math.sin(frame * 0.3) * 3 * s if is_talking else 0
    blink = (frame % 90) < 3
    
    # === BODY ===
    body_top = height * 0.52 + breathe
    body_w = 160 * s
    shoulder_w = 200 * s
    
    # Suit jacket with gradient
    pat = cairo.LinearGradient(cx - body_w, body_top, cx + body_w, height)
    pat.add_color_stop_rgb(0, pal['suit'][0] + 0.05, pal['suit'][1] + 0.05, pal['suit'][2] + 0.05)
    pat.add_color_stop_rgb(1, *pal['suit'])
    ctx.set_source(pat)
    
    ctx.move_to(cx - shoulder_w, body_top)
    ctx.curve_to(cx - shoulder_w - 10*s, body_top + 30*s, cx - body_w - 20*s, height * 0.7, cx - body_w - 15*s, height)
    ctx.line_to(cx + body_w + 15*s, height)
    ctx.curve_to(cx + body_w + 20*s, height * 0.7, cx + shoulder_w + 10*s, body_top + 30*s, cx + shoulder_w, body_top)
    ctx.close_path()
    ctx.fill()
    
    # Shoulder curves
    for side in [-1, 1]:
        ctx.set_source_rgb(pal['suit'][0] + 0.03, pal['suit'][1] + 0.03, pal['suit'][2] + 0.03)
        ctx.move_to(cx + side * body_w * 0.8, body_top + 5*s)
        ctx.curve_to(cx + side * shoulder_w, body_top - 15*s, cx + side * (shoulder_w + 25*s), body_top + 10*s, cx + side * shoulder_w, body_top + 40*s)
        ctx.curve_to(cx + side * (shoulder_w - 10*s), body_top + 25*s, cx + side * body_w * 0.9, body_top + 15*s, cx + side * body_w * 0.8, body_top + 5*s)
        ctx.fill()
    
    # Shirt / collar V
    ctx.set_source_rgb(*pal['shirt'])
    ctx.move_to(cx - 35*s, body_top)
    ctx.line_to(cx, body_top + 85*s)
    ctx.line_to(cx + 35*s, body_top)
    ctx.close_path()
    ctx.fill()
    
    # Tie
    pat = cairo.LinearGradient(cx, body_top, cx, body_top + 90*s)
    pat.add_color_stop_rgb(0, *pal['tie'])
    pat.add_color_stop_rgb(1, pal['tie'][0] * 0.7, pal['tie'][1] * 0.7, pal['tie'][2] * 0.7)
    ctx.set_source(pat)
    ctx.move_to(cx - 12*s, body_top + 5*s)
    ctx.line_to(cx, body_top + 80*s)
    ctx.line_to(cx + 12*s, body_top + 5*s)
    ctx.close_path()
    ctx.fill()
    # Tie knot
    _draw_gradient_ellipse(ctx, cx, body_top + 8*s, 8*s, 6*s, pal['tie'], 
                          (pal['tie'][0]*0.8, pal['tie'][1]*0.8, pal['tie'][2]*0.8))
    
    # === NECK ===
    neck_w = 28 * s
    neck_top = body_top - 35*s
    _draw_gradient_ellipse(ctx, cx, body_top - 15*s, neck_w, 30*s, pal['skin'], pal['skin_shade'])
    
    # === HEAD ===
    head_cy = height * 0.30 + breathe + talk_bounce
    head_rx = 85 * s
    head_ry = 105 * s
    
    # Hair (behind head)
    hair_func = HAIR_FUNCS.get(char_name, _draw_hair_scopey)
    hair_func(ctx, cx, head_cy, head_rx, head_ry, pal, s)
    
    # Head with gradient
    _draw_gradient_ellipse(ctx, cx, head_cy, head_rx, head_ry, pal['skin'], pal['skin_shade'])
    
    # === EARS ===
    for side in [-1, 1]:
        ear_x = cx + side * head_rx * 0.95
        ear_y = head_cy + 5*s
        _draw_gradient_ellipse(ctx, ear_x, ear_y, 12*s, 18*s, pal['skin'], pal['skin_shade'])
    
    # === EYES ===
    eye_y = head_cy - 10 * s
    eye_spacing = 38 * s
    
    for side in [-1, 1]:
        ex = cx + side * eye_spacing
        
        if blink:
            # Blink - just a line
            ctx.set_source_rgb(0.3, 0.25, 0.2)
            ctx.set_line_width(2 * s)
            ctx.move_to(ex - 16*s, eye_y)
            ctx.curve_to(ex - 8*s, eye_y + 3*s, ex + 8*s, eye_y + 3*s, ex + 16*s, eye_y)
            ctx.stroke()
        else:
            # Eye white
            _draw_gradient_ellipse(ctx, ex, eye_y, 18*s, 22*s, (0.97, 0.97, 0.98), (0.88, 0.88, 0.90))
            
            # Iris
            look_x = side * 2 * s if is_talking else 0
            iris_r = 11 * s
            _draw_gradient_ellipse(ctx, ex + look_x, eye_y, iris_r, iris_r,
                                  pal['eyes_iris'],
                                  (pal['eyes_iris'][0]*0.6, pal['eyes_iris'][1]*0.6, pal['eyes_iris'][2]*0.6))
            
            # Pupil
            ctx.set_source_rgb(0.05, 0.05, 0.08)
            ctx.arc(ex + look_x, eye_y, 5.5*s, 0, 2 * math.pi)
            ctx.fill()
            
            # Eye highlight
            ctx.set_source_rgba(1, 1, 1, 0.85)
            ctx.arc(ex + look_x - 4*s, eye_y - 5*s, 3*s, 0, 2 * math.pi)
            ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.4)
            ctx.arc(ex + look_x + 3*s, eye_y + 3*s, 1.5*s, 0, 2 * math.pi)
            ctx.fill()
            
            # Upper eyelid shadow
            ctx.set_source_rgba(pal['skin_shade'][0], pal['skin_shade'][1], pal['skin_shade'][2], 0.5)
            ctx.set_line_width(3 * s)
            ctx.move_to(ex - 18*s, eye_y - 5*s)
            ctx.curve_to(ex - 8*s, eye_y - 20*s, ex + 8*s, eye_y - 20*s, ex + 18*s, eye_y - 5*s)
            ctx.stroke()
    
    # Eyebrows
    brow_raise = -4 * s if is_talking else 0
    ctx.set_source_rgb(pal['hair'][0] * 0.7, pal['hair'][1] * 0.7, pal['hair'][2] * 0.7)
    ctx.set_line_width(3.5 * s)
    for side in [-1, 1]:
        bx = cx + side * eye_spacing
        by = eye_y - 28*s + brow_raise
        ctx.move_to(bx - 18*s, by + 3*s * side)
        ctx.curve_to(bx - 5*s, by - 5*s, bx + 5*s, by - 5*s, bx + 18*s, by + 2*s * side)
        ctx.stroke()
    
    # === NOSE ===
    nose_y = head_cy + 18 * s
    ctx.set_source_rgba(pal['skin_shade'][0], pal['skin_shade'][1], pal['skin_shade'][2], 0.6)
    ctx.set_line_width(2 * s)
    ctx.move_to(cx - 2*s, head_cy)
    ctx.curve_to(cx - 2*s, nose_y - 5*s, cx - 10*s, nose_y, cx - 8*s, nose_y + 3*s)
    ctx.stroke()
    # Nostril hint
    ctx.arc(cx - 5*s, nose_y + 2*s, 2.5*s, 0, 2 * math.pi)
    ctx.fill()
    ctx.arc(cx + 5*s, nose_y + 2*s, 2.5*s, 0, 2 * math.pi)
    ctx.fill()
    
    # === MOUTH ===
    mouth_y = head_cy + 45 * s
    _draw_mouth(ctx, cx, mouth_y, mouth_shape, s, pal)
    
    # === GLOW (subtle character accent around shoulders) ===
    ctx.set_source_rgba(*pal['glow'], 0.06)
    ctx.arc(cx, head_cy, head_ry * 1.8, 0, 2 * math.pi)
    ctx.fill()
    
    # Convert to PIL
    buf = surface.get_data()
    arr = np.frombuffer(buf, dtype=np.uint8).reshape((height, width, 4)).copy()
    # Cairo is BGRA, PIL needs RGBA
    arr[:, :, [0, 2]] = arr[:, :, [2, 0]]
    return Image.fromarray(arr, 'RGBA')


if __name__ == '__main__':
    import os
    os.makedirs('test_vector', exist_ok=True)
    
    for name in ['kah', 'scopey', 'jim', 'raj']:
        for shape in ['X', 'A', 'C', 'D', 'E']:
            img = draw_character(name, 500, 700, frame=10, mouth_shape=shape, is_talking=(shape != 'X'))
            bg = Image.new('RGBA', (500, 700), (15, 12, 18, 255))
            bg = Image.alpha_composite(bg, img)
            bg.convert('RGB').save(f'test_vector/{name}_{shape}.png')
    
    # Animation GIF
    frames = []
    shapes = ['X', 'A', 'B', 'C', 'D', 'C', 'A', 'E', 'F', 'D', 'C', 'B', 'A', 'X']
    for f in range(42):
        shape = shapes[f % len(shapes)]
        img = draw_character('kah', 500, 700, frame=f, mouth_shape=shape, is_talking=(shape != 'X'))
        bg = Image.new('RGBA', (500, 700), (15, 12, 18, 255))
        bg = Image.alpha_composite(bg, img)
        frames.append(bg.convert('RGB'))
    frames[0].save('test_vector/kah_talking.gif', save_all=True, append_images=frames[1:], duration=42, loop=0)
    
    print("Saved to test_vector/")
