"""Vector characters v2 - Clean cartoon illustration style.
Better proportions, proper anatomy, expressive faces.
Think: Headspace app / Slack illustrations / corporate cartoon style.
"""
import math, cairo, io
import numpy as np
from PIL import Image


PALETTES = {
    'kah': {
        'skin': (0.88, 0.73, 0.60), 'skin_shadow': (0.72, 0.58, 0.46), 'skin_highlight': (0.95, 0.82, 0.70),
        'hair': (0.22, 0.18, 0.14), 'hair_highlight': (0.35, 0.28, 0.20),
        'suit': (0.15, 0.13, 0.20), 'suit_light': (0.22, 0.18, 0.28),
        'shirt': (1.0, 1.0, 1.0), 'tie': (0.72, 0.15, 0.18),
        'iris': (0.32, 0.48, 0.28), 'accent': (0.95, 0.75, 0.20),
    },
    'scopey': {
        'skin': (0.85, 0.70, 0.58), 'skin_shadow': (0.70, 0.55, 0.44), 'skin_highlight': (0.93, 0.80, 0.68),
        'hair': (0.18, 0.16, 0.22), 'hair_highlight': (0.28, 0.24, 0.35),
        'suit': (0.12, 0.14, 0.22), 'suit_light': (0.18, 0.20, 0.30),
        'shirt': (0.22, 0.24, 0.32), 'tie': (0.0, 0.72, 0.82),
        'iris': (0.28, 0.55, 0.62), 'accent': (0.0, 0.90, 1.0),
    },
    'jim': {
        'skin': (0.90, 0.72, 0.58), 'skin_shadow': (0.74, 0.56, 0.44), 'skin_highlight': (0.96, 0.82, 0.70),
        'hair': (0.55, 0.25, 0.08), 'hair_highlight': (0.72, 0.38, 0.15),
        'suit': (0.18, 0.14, 0.10), 'suit_light': (0.25, 0.20, 0.15),
        'shirt': (0.98, 0.96, 0.92), 'tie': (0.82, 0.42, 0.12),
        'iris': (0.38, 0.52, 0.30), 'accent': (1.0, 0.50, 0.20),
    },
    'raj': {
        'skin': (0.60, 0.42, 0.30), 'skin_shadow': (0.48, 0.32, 0.22), 'skin_highlight': (0.70, 0.52, 0.40),
        'hair': (0.10, 0.08, 0.12), 'hair_highlight': (0.18, 0.14, 0.22),
        'suit': (0.14, 0.10, 0.18), 'suit_light': (0.20, 0.15, 0.25),
        'shirt': (0.95, 0.93, 0.96), 'tie': (0.50, 0.18, 0.65),
        'iris': (0.28, 0.20, 0.15), 'accent': (0.70, 0.30, 0.95),
    },
}


def _ellipse(ctx, cx, cy, rx, ry):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def _grad_ellipse(ctx, cx, cy, rx, ry, c1, c2, highlight_offset=-0.3):
    pat = cairo.RadialGradient(0, highlight_offset * ry, rx * 0.2, 0, 0, max(rx, ry))
    pat.add_color_stop_rgb(0, *c1)
    pat.add_color_stop_rgb(1, *c2)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    ctx.set_source(pat)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def draw_character(char_name, width, height, frame=0, mouth_shape='X', is_talking=False):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    
    p = PALETTES.get(char_name, PALETTES['scopey'])
    cx = width / 2
    s = min(width, height) / 800  # scale factor
    
    # Animations
    breathe = math.sin(frame * 0.04) * 1.5 * s
    talk_bob = math.sin(frame * 0.25) * 2.5 * s if is_talking else 0
    blink = (frame % 100) < 3
    eye_squint = 0.15 if is_talking and (frame % 40 < 5) else 0
    
    # Proportions - head is ~1/3 of total height for cartoon look
    head_center_y = height * 0.32 + breathe + talk_bob
    head_rx = 92 * s
    head_ry = 108 * s
    body_top_y = head_center_y + head_ry * 0.75
    
    # ==================== BODY ====================
    # Shoulders & torso - natural curve
    shoulder_w = 175 * s
    waist_w = 130 * s
    
    # Suit body
    pat = cairo.LinearGradient(cx - shoulder_w, body_top_y, cx + shoulder_w, height)
    pat.add_color_stop_rgb(0, *p['suit_light'])
    pat.add_color_stop_rgb(0.4, *p['suit'])
    pat.add_color_stop_rgb(1, p['suit'][0] * 0.85, p['suit'][1] * 0.85, p['suit'][2] * 0.85)
    ctx.set_source(pat)
    
    ctx.move_to(cx - shoulder_w, body_top_y + 25*s)
    # Left shoulder curve
    ctx.curve_to(cx - shoulder_w - 15*s, body_top_y + 60*s,
                 cx - waist_w - 5*s, height * 0.75,
                 cx - waist_w, height)
    ctx.line_to(cx + waist_w, height)
    # Right shoulder curve  
    ctx.curve_to(cx + waist_w + 5*s, height * 0.75,
                 cx + shoulder_w + 15*s, body_top_y + 60*s,
                 cx + shoulder_w, body_top_y + 25*s)
    ctx.close_path()
    ctx.fill()
    
    # Shoulder roundness
    for side in [-1, 1]:
        _grad_ellipse(ctx, cx + side * (shoulder_w - 20*s), body_top_y + 20*s,
                     45*s, 35*s, p['suit_light'], p['suit'])
    
    # Collar / shirt V
    ctx.set_source_rgb(*p['shirt'])
    ctx.move_to(cx - 40*s, body_top_y + 10*s)
    ctx.curve_to(cx - 25*s, body_top_y + 40*s, cx - 10*s, body_top_y + 70*s, cx, body_top_y + 90*s)
    ctx.curve_to(cx + 10*s, body_top_y + 70*s, cx + 25*s, body_top_y + 40*s, cx + 40*s, body_top_y + 10*s)
    ctx.close_path()
    ctx.fill()
    
    # Tie
    pat = cairo.LinearGradient(cx, body_top_y + 15*s, cx, body_top_y + 95*s)
    pat.add_color_stop_rgb(0, *p['tie'])
    pat.add_color_stop_rgb(1, p['tie'][0]*0.65, p['tie'][1]*0.65, p['tie'][2]*0.65)
    ctx.set_source(pat)
    ctx.move_to(cx - 10*s, body_top_y + 18*s)
    ctx.line_to(cx - 14*s, body_top_y + 85*s)
    ctx.line_to(cx, body_top_y + 92*s)
    ctx.line_to(cx + 14*s, body_top_y + 85*s)
    ctx.line_to(cx + 10*s, body_top_y + 18*s)
    ctx.close_path()
    ctx.fill()
    # Tie knot
    _grad_ellipse(ctx, cx, body_top_y + 18*s, 10*s, 7*s, p['tie'],
                 (p['tie'][0]*0.8, p['tie'][1]*0.8, p['tie'][2]*0.8))
    
    # Lapel lines
    ctx.set_source_rgba(1, 1, 1, 0.05)
    ctx.set_line_width(1.5 * s)
    for side in [-1, 1]:
        ctx.move_to(cx + side * 38*s, body_top_y + 12*s)
        ctx.curve_to(cx + side * 30*s, body_top_y + 50*s,
                    cx + side * 20*s, body_top_y + 80*s,
                    cx + side * 5*s, body_top_y + 88*s)
        ctx.stroke()
    
    # ==================== NECK ====================
    neck_w = 30 * s
    ctx.set_source_rgb(*p['skin_shadow'])
    ctx.move_to(cx - neck_w, body_top_y + 5*s)
    ctx.curve_to(cx - neck_w * 1.1, body_top_y - 15*s, cx - neck_w, head_center_y + head_ry * 0.6, cx, head_center_y + head_ry * 0.7)
    ctx.curve_to(cx + neck_w, head_center_y + head_ry * 0.6, cx + neck_w * 1.1, body_top_y - 15*s, cx + neck_w, body_top_y + 5*s)
    ctx.close_path()
    ctx.fill()
    
    # ==================== HEAD ====================
    # Hair behind head first
    _draw_hair_behind(ctx, char_name, cx, head_center_y, head_rx, head_ry, p, s)
    
    # Head shape - slightly elongated oval with jaw
    pat = cairo.RadialGradient(cx - head_rx * 0.2, head_center_y - head_ry * 0.3, head_rx * 0.1,
                               cx, head_center_y, head_ry)
    pat.add_color_stop_rgb(0, *p['skin_highlight'])
    pat.add_color_stop_rgb(0.6, *p['skin'])
    pat.add_color_stop_rgb(1, *p['skin_shadow'])
    ctx.set_source(pat)
    
    # Custom head shape with chin
    ctx.move_to(cx, head_center_y - head_ry)
    ctx.curve_to(cx + head_rx * 0.8, head_center_y - head_ry,
                cx + head_rx, head_center_y - head_ry * 0.4,
                cx + head_rx, head_center_y)
    ctx.curve_to(cx + head_rx, head_center_y + head_ry * 0.4,
                cx + head_rx * 0.7, head_center_y + head_ry * 0.8,
                cx, head_center_y + head_ry)  # chin
    ctx.curve_to(cx - head_rx * 0.7, head_center_y + head_ry * 0.8,
                cx - head_rx, head_center_y + head_ry * 0.4,
                cx - head_rx, head_center_y)
    ctx.curve_to(cx - head_rx, head_center_y - head_ry * 0.4,
                cx - head_rx * 0.8, head_center_y - head_ry,
                cx, head_center_y - head_ry)
    ctx.fill()
    
    # Hair on top of head
    _draw_hair_front(ctx, char_name, cx, head_center_y, head_rx, head_ry, p, s)
    
    # Ears
    for side in [-1, 1]:
        ear_x = cx + side * head_rx * 0.92
        ear_y = head_center_y + 5*s
        _grad_ellipse(ctx, ear_x, ear_y, 10*s, 16*s, p['skin'], p['skin_shadow'])
        # Inner ear
        _grad_ellipse(ctx, ear_x + side * 2*s, ear_y, 5*s, 9*s, p['skin_shadow'], p['skin_shadow'])
    
    # ==================== EYES ====================
    eye_y = head_center_y - 8 * s
    eye_gap = 35 * s
    eye_w = 20 * s
    eye_h = 24 * s
    
    for side in [-1, 1]:
        ex = cx + side * eye_gap
        
        if blink:
            ctx.set_source_rgb(*p['skin_shadow'])
            ctx.set_line_width(2.5 * s)
            ctx.move_to(ex - eye_w, eye_y)
            ctx.curve_to(ex - eye_w * 0.3, eye_y + 4*s, ex + eye_w * 0.3, eye_y + 4*s, ex + eye_w, eye_y)
            ctx.stroke()
        else:
            actual_eye_h = eye_h * (1 - eye_squint)
            
            # Eye white with subtle shadow
            _grad_ellipse(ctx, ex, eye_y, eye_w, actual_eye_h,
                        (0.98, 0.98, 1.0), (0.90, 0.89, 0.92))
            
            # Iris
            look_offset = side * 2.5 * s if is_talking else 0
            iris_r = 12 * s
            pat = cairo.RadialGradient(ex + look_offset - 2*s, eye_y - 2*s, iris_r * 0.1,
                                      ex + look_offset, eye_y, iris_r)
            pat.add_color_stop_rgb(0, p['iris'][0] * 1.3, p['iris'][1] * 1.3, p['iris'][2] * 1.3)
            pat.add_color_stop_rgb(0.7, *p['iris'])
            pat.add_color_stop_rgb(1, p['iris'][0] * 0.5, p['iris'][1] * 0.5, p['iris'][2] * 0.5)
            ctx.set_source(pat)
            ctx.arc(ex + look_offset, eye_y, iris_r, 0, 2 * math.pi)
            ctx.fill()
            
            # Pupil
            ctx.set_source_rgb(0.04, 0.04, 0.06)
            ctx.arc(ex + look_offset, eye_y, 6*s, 0, 2 * math.pi)
            ctx.fill()
            
            # Highlights
            ctx.set_source_rgba(1, 1, 1, 0.92)
            ctx.arc(ex + look_offset - 4*s, eye_y - 5*s, 3.5*s, 0, 2 * math.pi)
            ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.5)
            ctx.arc(ex + look_offset + 3*s, eye_y + 3*s, 1.8*s, 0, 2 * math.pi)
            ctx.fill()
            
            # Upper eyelid
            ctx.set_source_rgba(p['skin'][0] * 0.85, p['skin'][1] * 0.85, p['skin'][2] * 0.85, 0.7)
            ctx.set_line_width(3.5 * s)
            ctx.move_to(ex - eye_w - 2*s, eye_y)
            ctx.curve_to(ex - eye_w * 0.4, eye_y - actual_eye_h - 2*s,
                        ex + eye_w * 0.4, eye_y - actual_eye_h - 2*s,
                        ex + eye_w + 2*s, eye_y)
            ctx.stroke()
            
            # Eyelashes (subtle)
            ctx.set_source_rgba(p['hair'][0], p['hair'][1], p['hair'][2], 0.6)
            ctx.set_line_width(2 * s)
            ctx.move_to(ex - eye_w - 2*s, eye_y + 2*s)
            ctx.curve_to(ex - eye_w * 0.4, eye_y - actual_eye_h - 4*s,
                        ex + eye_w * 0.4, eye_y - actual_eye_h - 4*s,
                        ex + eye_w + 2*s, eye_y + 2*s)
            ctx.stroke()
    
    # Eyebrows
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(4 * s)
    brow_lift = -3*s if is_talking else 0
    for side in [-1, 1]:
        bx = cx + side * eye_gap
        by = eye_y - 30*s + brow_lift
        ctx.set_source_rgb(p['hair'][0] * 0.6, p['hair'][1] * 0.6, p['hair'][2] * 0.6)
        ctx.move_to(bx - 16*s, by + 4*s * (1 if side == -1 else -0.5))
        ctx.curve_to(bx - 5*s, by - 3*s, bx + 5*s, by - 3*s,
                    bx + 16*s, by + 4*s * (1 if side == 1 else -0.5))
        ctx.stroke()
    
    # ==================== NOSE ====================
    nose_y = head_center_y + 20 * s
    ctx.set_source_rgba(p['skin_shadow'][0], p['skin_shadow'][1], p['skin_shadow'][2], 0.45)
    ctx.set_line_width(2 * s)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(cx, head_center_y)
    ctx.curve_to(cx + 2*s, nose_y - 8*s, cx + 8*s, nose_y - 2*s, cx + 6*s, nose_y + 2*s)
    ctx.stroke()
    ctx.move_to(cx + 6*s, nose_y + 2*s)
    ctx.curve_to(cx + 2*s, nose_y + 5*s, cx - 2*s, nose_y + 5*s, cx - 6*s, nose_y + 2*s)
    ctx.stroke()
    
    # ==================== MOUTH ====================
    mouth_y = head_center_y + 48 * s
    _draw_mouth_v2(ctx, cx, mouth_y, mouth_shape, s, p)
    
    # Chin shadow
    ctx.set_source_rgba(p['skin_shadow'][0], p['skin_shadow'][1], p['skin_shadow'][2], 0.2)
    _ellipse(ctx, cx, head_center_y + head_ry * 0.65, head_rx * 0.5, 15*s)
    ctx.fill()
    
    # Convert
    buf = surface.get_data()
    arr = np.frombuffer(buf, dtype=np.uint8).reshape((height, width, 4)).copy()
    arr[:, :, [0, 2]] = arr[:, :, [2, 0]]
    return Image.fromarray(arr, 'RGBA')


def _draw_hair_behind(ctx, name, cx, cy, rx, ry, p, s):
    """Hair that goes behind the head."""
    ctx.set_source_rgb(*p['hair'])
    if name == 'raj':
        # Longer hair on sides
        for side in [-1, 1]:
            ctx.move_to(cx + side * rx * 0.85, cy - ry * 0.5)
            ctx.curve_to(cx + side * rx * 1.15, cy - ry * 0.3,
                        cx + side * rx * 1.2, cy + ry * 0.3,
                        cx + side * rx * 1.0, cy + ry * 0.5)
            ctx.curve_to(cx + side * rx * 0.95, cy + ry * 0.2,
                        cx + side * rx * 1.0, cy - ry * 0.1,
                        cx + side * rx * 0.85, cy - ry * 0.5)
            ctx.fill()


def _draw_hair_front(ctx, name, cx, cy, rx, ry, p, s):
    """Hair on top/front of head."""
    # Base hair mass
    pat = cairo.LinearGradient(cx - rx, cy - ry, cx + rx, cy - ry * 0.3)
    pat.add_color_stop_rgb(0, *p['hair'])
    pat.add_color_stop_rgb(0.5, *p['hair_highlight'])
    pat.add_color_stop_rgb(1, *p['hair'])
    ctx.set_source(pat)
    
    if name == 'kah':
        # Neat, swept back
        ctx.move_to(cx - rx * 0.95, cy - ry * 0.2)
        ctx.curve_to(cx - rx * 1.02, cy - ry * 0.7, cx - rx * 0.5, cy - ry * 1.12, cx, cy - ry * 1.15)
        ctx.curve_to(cx + rx * 0.5, cy - ry * 1.12, cx + rx * 1.02, cy - ry * 0.7, cx + rx * 0.95, cy - ry * 0.2)
        ctx.curve_to(cx + rx * 0.8, cy - ry * 0.5, cx + rx * 0.3, cy - ry * 0.7, cx, cy - ry * 0.72)
        ctx.curve_to(cx - rx * 0.3, cy - ry * 0.7, cx - rx * 0.8, cy - ry * 0.5, cx - rx * 0.95, cy - ry * 0.2)
        ctx.fill()
        
    elif name == 'scopey':
        # Short, slightly tousled
        ctx.move_to(cx - rx * 0.92, cy - ry * 0.15)
        ctx.curve_to(cx - rx * 1.0, cy - ry * 0.75, cx - rx * 0.6, cy - ry * 1.15, cx - rx * 0.1, cy - ry * 1.2)
        ctx.curve_to(cx + rx * 0.15, cy - ry * 1.25, cx + rx * 0.5, cy - ry * 1.18, cx + rx * 0.8, cy - ry * 1.1)
        ctx.curve_to(cx + rx * 1.0, cy - ry * 0.75, cx + rx * 0.98, cy - ry * 0.4, cx + rx * 0.92, cy - ry * 0.15)
        ctx.curve_to(cx + rx * 0.75, cy - ry * 0.45, cx + rx * 0.2, cy - ry * 0.65, cx, cy - ry * 0.68)
        ctx.curve_to(cx - rx * 0.2, cy - ry * 0.65, cx - rx * 0.75, cy - ry * 0.45, cx - rx * 0.92, cy - ry * 0.15)
        ctx.fill()
        
    elif name == 'jim':
        # Styled up, energetic
        ctx.move_to(cx - rx * 0.9, cy - ry * 0.15)
        ctx.curve_to(cx - rx * 1.05, cy - ry * 0.8, cx - rx * 0.5, cy - ry * 1.2, cx, cy - ry * 1.28)
        ctx.curve_to(cx + rx * 0.6, cy - ry * 1.22, cx + rx * 1.05, cy - ry * 0.8, cx + rx * 0.9, cy - ry * 0.15)
        ctx.curve_to(cx + rx * 0.75, cy - ry * 0.5, cx + rx * 0.3, cy - ry * 0.7, cx, cy - ry * 0.72)
        ctx.curve_to(cx - rx * 0.3, cy - ry * 0.7, cx - rx * 0.75, cy - ry * 0.5, cx - rx * 0.9, cy - ry * 0.15)
        ctx.fill()
        # Volume bump
        ctx.set_source_rgba(*p['hair_highlight'], 0.5)
        ctx.move_to(cx - rx * 0.2, cy - ry * 1.0)
        ctx.curve_to(cx, cy - ry * 1.32, cx + rx * 0.4, cy - ry * 1.28, cx + rx * 0.3, cy - ry * 1.0)
        ctx.curve_to(cx + rx * 0.1, cy - ry * 1.15, cx - rx * 0.1, cy - ry * 1.15, cx - rx * 0.2, cy - ry * 1.0)
        ctx.fill()
        
    elif name == 'raj':
        # Thick, wavy
        ctx.move_to(cx - rx * 0.95, cy - ry * 0.15)
        ctx.curve_to(cx - rx * 1.08, cy - ry * 0.85, cx - rx * 0.55, cy - ry * 1.22, cx, cy - ry * 1.25)
        ctx.curve_to(cx + rx * 0.55, cy - ry * 1.22, cx + rx * 1.08, cy - ry * 0.85, cx + rx * 0.95, cy - ry * 0.15)
        ctx.curve_to(cx + rx * 0.8, cy - ry * 0.5, cx + rx * 0.3, cy - ry * 0.72, cx, cy - ry * 0.75)
        ctx.curve_to(cx - rx * 0.3, cy - ry * 0.72, cx - rx * 0.8, cy - ry * 0.5, cx - rx * 0.95, cy - ry * 0.15)
        ctx.fill()


def _draw_mouth_v2(ctx, cx, cy, shape, s, p):
    """Clean mouth shapes."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    
    if shape == 'X' or shape is None:
        ctx.set_source_rgba(p['skin_shadow'][0], p['skin_shadow'][1], p['skin_shadow'][2], 0.6)
        ctx.set_line_width(2.5 * s)
        ctx.move_to(cx - 22*s, cy)
        ctx.curve_to(cx - 10*s, cy + 4*s, cx + 10*s, cy + 4*s, cx + 22*s, cy)
        ctx.stroke()
    elif shape in ('A', 'G', 'H'):
        w, h = (15, 10) if shape == 'A' else (18, 14)
        # Mouth opening
        pat = cairo.RadialGradient(cx, cy, 2*s, cx, cy, h*s)
        pat.add_color_stop_rgb(0, 0.15, 0.04, 0.06)
        pat.add_color_stop_rgb(1, 0.25, 0.08, 0.10)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 2*s, w*s, h*s)
        ctx.fill()
        # Lips
        ctx.set_source_rgba(p['skin_shadow'][0] * 0.9, p['skin_shadow'][1] * 0.75, p['skin_shadow'][2] * 0.75, 0.7)
        ctx.set_line_width(2.5 * s)
        _ellipse(ctx, cx, cy + 2*s, w*s, h*s)
        ctx.stroke()
    elif shape == 'B':
        ctx.set_source_rgba(p['skin_shadow'][0] * 0.8, p['skin_shadow'][1] * 0.6, p['skin_shadow'][2] * 0.6, 0.8)
        ctx.set_line_width(3 * s)
        ctx.move_to(cx - 24*s, cy)
        ctx.line_to(cx + 24*s, cy)
        ctx.stroke()
    elif shape == 'C':
        # Round "oh"
        pat = cairo.RadialGradient(cx, cy, 2*s, cx, cy + 3*s, 16*s)
        pat.add_color_stop_rgb(0, 0.12, 0.03, 0.05)
        pat.add_color_stop_rgb(1, 0.22, 0.06, 0.08)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 3*s, 16*s, 18*s)
        ctx.fill()
        # Teeth
        ctx.set_source_rgba(0.95, 0.93, 0.90, 0.85)
        ctx.rectangle(cx - 10*s, cy - 10*s, 20*s, 8*s)
        ctx.fill()
        # Lip
        ctx.set_source_rgba(p['skin_shadow'][0] * 0.85, p['skin_shadow'][1] * 0.7, p['skin_shadow'][2] * 0.7, 0.6)
        ctx.set_line_width(2.5 * s)
        _ellipse(ctx, cx, cy + 3*s, 16*s, 18*s)
        ctx.stroke()
    elif shape == 'D':
        # Big open "ah"
        pat = cairo.RadialGradient(cx, cy, 2*s, cx, cy + 4*s, 22*s)
        pat.add_color_stop_rgb(0, 0.10, 0.02, 0.04)
        pat.add_color_stop_rgb(1, 0.20, 0.05, 0.07)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 4*s, 22*s, 20*s)
        ctx.fill()
        # Teeth
        ctx.set_source_rgba(0.95, 0.93, 0.90, 0.9)
        ctx.rectangle(cx - 14*s, cy - 12*s, 28*s, 8*s)
        ctx.fill()
        # Tongue
        ctx.set_source_rgb(0.72, 0.38, 0.38)
        _ellipse(ctx, cx, cy + 14*s, 14*s, 8*s)
        ctx.fill()
    elif shape == 'E':
        # Wide "ee"
        pat = cairo.RadialGradient(cx, cy, 2*s, cx, cy + 2*s, 14*s)
        pat.add_color_stop_rgb(0, 0.12, 0.03, 0.05)
        pat.add_color_stop_rgb(1, 0.22, 0.06, 0.08)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 2*s, 28*s, 12*s)
        ctx.fill()
        ctx.set_source_rgba(0.95, 0.93, 0.90, 0.85)
        ctx.rectangle(cx - 18*s, cy - 6*s, 36*s, 6*s)
        ctx.fill()
    elif shape == 'F':
        ctx.set_source_rgba(p['skin_shadow'][0] * 0.8, p['skin_shadow'][1] * 0.6, p['skin_shadow'][2] * 0.6, 0.7)
        ctx.set_line_width(2.5 * s)
        ctx.move_to(cx - 22*s, cy + 2*s)
        ctx.line_to(cx + 22*s, cy + 2*s)
        ctx.stroke()
        ctx.set_source_rgba(0.95, 0.93, 0.90, 0.8)
        ctx.rectangle(cx - 12*s, cy - 5*s, 24*s, 6*s)
        ctx.fill()


if __name__ == '__main__':
    import os
    os.makedirs('test_vector_v2', exist_ok=True)
    
    for name in ['kah', 'scopey', 'jim', 'raj']:
        for shape in ['X', 'A', 'C', 'D', 'E']:
            img = draw_character(name, 500, 700, frame=15, mouth_shape=shape, is_talking=(shape != 'X'))
            bg = Image.new('RGBA', (500, 700), (12, 10, 18, 255))
            bg = Image.alpha_composite(bg, img)
            bg.convert('RGB').save(f'test_vector_v2/{name}_{shape}.png')
    
    print("Saved to test_vector_v2/")
