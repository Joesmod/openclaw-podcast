"""Vector characters v3 - High-quality bust-shot cartoon illustrations.
Headspace/Slack illustration style: clean, friendly, professional.
Chest-up framing with visible arms/hands, large cartoon heads, gradients & shadows.
"""
import math, cairo, io
import numpy as np
from PIL import Image

PALETTES = {
    'kah': {
        'skin': (0.91, 0.76, 0.62), 'skin_shadow': (0.74, 0.58, 0.46),
        'skin_highlight': (0.97, 0.86, 0.74), 'skin_blush': (0.92, 0.65, 0.58),
        'hair': (0.20, 0.16, 0.12), 'hair_highlight': (0.38, 0.30, 0.22),
        'suit': (0.12, 0.10, 0.16), 'suit_light': (0.20, 0.16, 0.24),
        'suit_dark': (0.08, 0.06, 0.10),
        'shirt': (1.0, 1.0, 1.0), 'tie': (0.78, 0.62, 0.15),
        'iris': (0.35, 0.50, 0.30), 'accent': (0.95, 0.75, 0.20),
        'lip': (0.75, 0.45, 0.42),
        'hand': (0.88, 0.73, 0.60),
    },
    'scopey': {
        'skin': (0.87, 0.72, 0.60), 'skin_shadow': (0.72, 0.56, 0.45),
        'skin_highlight': (0.95, 0.82, 0.70), 'skin_blush': (0.88, 0.62, 0.55),
        'hair': (0.16, 0.14, 0.20), 'hair_highlight': (0.30, 0.26, 0.38),
        'suit': (0.10, 0.12, 0.20), 'suit_light': (0.16, 0.18, 0.28),
        'suit_dark': (0.06, 0.08, 0.14),
        'shirt': (0.18, 0.20, 0.28), 'tie': (0.0, 0.72, 0.85),
        'iris': (0.30, 0.55, 0.62), 'accent': (0.0, 0.90, 1.0),
        'lip': (0.70, 0.42, 0.40),
        'hand': (0.84, 0.70, 0.58),
    },
    'jim': {
        'skin': (0.93, 0.76, 0.62), 'skin_shadow': (0.76, 0.58, 0.46),
        'skin_highlight': (0.98, 0.86, 0.74), 'skin_blush': (0.94, 0.66, 0.56),
        'hair': (0.58, 0.28, 0.10), 'hair_highlight': (0.75, 0.42, 0.18),
        'suit': (0.16, 0.12, 0.08), 'suit_light': (0.24, 0.18, 0.12),
        'suit_dark': (0.10, 0.07, 0.04),
        'shirt': (0.98, 0.96, 0.92), 'tie': (0.85, 0.45, 0.12),
        'iris': (0.40, 0.55, 0.32), 'accent': (1.0, 0.50, 0.20),
        'lip': (0.78, 0.48, 0.44),
        'hand': (0.90, 0.74, 0.60),
    },
    'raj': {
        'skin': (0.58, 0.40, 0.28), 'skin_shadow': (0.44, 0.30, 0.20),
        'skin_highlight': (0.68, 0.50, 0.38), 'skin_blush': (0.60, 0.38, 0.32),
        'hair': (0.08, 0.06, 0.10), 'hair_highlight': (0.16, 0.12, 0.20),
        'suit': (0.12, 0.08, 0.16), 'suit_light': (0.18, 0.14, 0.24),
        'suit_dark': (0.07, 0.04, 0.10),
        'shirt': (0.96, 0.94, 0.97), 'tie': (0.52, 0.20, 0.68),
        'iris': (0.26, 0.18, 0.14), 'accent': (0.70, 0.30, 0.95),
        'lip': (0.52, 0.30, 0.28),
        'hand': (0.55, 0.38, 0.26),
    },
}

# Character-specific traits
CHAR_TRAITS = {
    'kah': {'hair_style': 'swept_back', 'face_shape': 'strong_jaw', 'glasses': False, 'beard': False,
            'gesture': 'steeple', 'brow_style': 'confident'},
    'scopey': {'hair_style': 'messy_short', 'face_shape': 'round', 'glasses': True, 'beard': True,
               'gesture': 'chin_rest', 'brow_style': 'curious'},
    'jim': {'hair_style': 'pompadour', 'face_shape': 'angular', 'glasses': False, 'beard': False,
            'gesture': 'open_palm', 'brow_style': 'expressive'},
    'raj': {'hair_style': 'thick_wavy', 'face_shape': 'oval', 'glasses': True, 'beard': True,
            'gesture': 'thoughtful', 'brow_style': 'calm'},
}


def _ellipse(ctx, cx, cy, rx, ry):
    """Draw ellipse path (does not fill/stroke)."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def _fill_ellipse(ctx, cx, cy, rx, ry, color):
    ctx.set_source_rgb(*color)
    _ellipse(ctx, cx, cy, rx, ry)
    ctx.fill()


def _fill_ellipse_a(ctx, cx, cy, rx, ry, r, g, b, a):
    ctx.set_source_rgba(r, g, b, a)
    _ellipse(ctx, cx, cy, rx, ry)
    ctx.fill()


def _grad_ellipse(ctx, cx, cy, rx, ry, c_light, c_dark, hl_off_y=-0.35):
    pat = cairo.RadialGradient(0, hl_off_y * ry, rx * 0.15, 0, 0, max(rx, ry) * 1.1)
    pat.add_color_stop_rgb(0, *c_light)
    pat.add_color_stop_rgb(1, *c_dark)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    ctx.set_source(pat)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def _rounded_rect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.arc(x + w - r, y + r, r, 1.5 * math.pi, 2 * math.pi)
    ctx.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi)
    ctx.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi)
    ctx.close_path()


def _soft_shadow(ctx, cx, cy, rx, ry, alpha=0.15):
    """Soft drop shadow under an element."""
    pat = cairo.RadialGradient(cx, cy, 0, cx, cy, max(rx, ry))
    pat.add_color_stop_rgba(0, 0, 0, alpha, alpha)
    pat.add_color_stop_rgba(0.6, 0, 0, alpha * 0.4, alpha * 0.4)
    pat.add_color_stop_rgba(1, 0, 0, 0, 0)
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
    traits = CHAR_TRAITS.get(char_name, CHAR_TRAITS['scopey'])
    cx = width / 2
    s = min(width, height) / 700  # scale factor

    # === Animations ===
    breathe = math.sin(frame * 0.035) * 2.0 * s
    talk_bob = math.sin(frame * 0.22) * 3.0 * s if is_talking else 0
    blink = (frame % 120) < 3
    eye_squint = 0.12 if is_talking and (frame % 50 < 6) else 0
    # Subtle shoulder sway when talking
    talk_sway = math.sin(frame * 0.15) * 2.0 * s if is_talking else 0
    # Hand gesture animation
    gesture_phase = math.sin(frame * 0.08) * s

    # === Layout: bust shot, head ~40% of frame ===
    head_h = height * 0.40
    head_ry = head_h / 2
    head_rx = head_ry * 0.82
    head_cy = height * 0.34 + breathe + talk_bob
    body_top = head_cy + head_ry * 0.68
    shoulder_w = 165 * s
    neck_w = 28 * s

    # ==================== BODY / TORSO ====================
    _draw_body(ctx, cx, body_top, shoulder_w, neck_w, width, height, p, s, talk_sway, breathe)

    # ==================== ARMS / HANDS ====================
    _draw_arms(ctx, char_name, cx, body_top, shoulder_w, width, height, p, s, gesture_phase, is_talking, frame)

    # ==================== NECK ====================
    _draw_neck(ctx, cx, head_cy, head_ry, body_top, neck_w, p, s)

    # ==================== HAIR BEHIND ====================
    _draw_hair_behind(ctx, char_name, cx, head_cy, head_rx, head_ry, p, s)

    # ==================== HEAD ====================
    _draw_head(ctx, cx, head_cy, head_rx, head_ry, p, traits, s)

    # ==================== HAIR FRONT ====================
    _draw_hair_front(ctx, char_name, cx, head_cy, head_rx, head_ry, p, s)

    # ==================== EARS ====================
    _draw_ears(ctx, cx, head_cy, head_rx, head_ry, p, s)

    # ==================== GLASSES (if applicable) ====================
    if traits.get('glasses'):
        _draw_glasses(ctx, cx, head_cy, head_rx, head_ry, p, s)

    # ==================== EYES ====================
    _draw_eyes(ctx, cx, head_cy, head_rx, head_ry, p, traits, s, blink, eye_squint, is_talking, frame)

    # ==================== EYEBROWS ====================
    _draw_eyebrows(ctx, cx, head_cy, head_rx, p, traits, s, is_talking)

    # ==================== NOSE ====================
    _draw_nose(ctx, cx, head_cy, head_ry, p, s, char_name)

    # ==================== BEARD ====================
    if traits.get('beard'):
        _draw_beard(ctx, cx, head_cy, head_rx, head_ry, p, s, char_name)

    # ==================== MOUTH ====================
    mouth_y = head_cy + head_ry * 0.45
    _draw_mouth(ctx, cx, mouth_y, mouth_shape, s, p)

    # ==================== CHEEK BLUSH ====================
    for side in [-1, 1]:
        _fill_ellipse_a(ctx, cx + side * head_rx * 0.55, head_cy + head_ry * 0.22,
                        14 * s, 8 * s, *p['skin_blush'], 0.18)

    # Convert cairo BGRA -> PIL RGBA
    buf = surface.get_data()
    arr = np.frombuffer(buf, dtype=np.uint8).reshape((height, width, 4)).copy()
    arr[:, :, [0, 2]] = arr[:, :, [2, 0]]  # BGRA -> RGBA
    return Image.fromarray(arr, 'RGBA')


# ===============================================================
#  BODY
# ===============================================================
def _draw_body(ctx, cx, body_top, shoulder_w, neck_w, width, height, p, s, sway, breathe):
    # Drop shadow under body
    _soft_shadow(ctx, cx, body_top + 10 * s, shoulder_w * 1.1, 20 * s, 0.10)

    # Main torso shape with natural shoulder curves
    pat = cairo.LinearGradient(cx - shoulder_w, body_top, cx + shoulder_w, height)
    pat.add_color_stop_rgb(0, *p['suit_light'])
    pat.add_color_stop_rgb(0.35, *p['suit'])
    pat.add_color_stop_rgb(1, *p['suit_dark'])
    ctx.set_source(pat)

    sw = shoulder_w
    ctx.move_to(cx - neck_w * 1.2, body_top)
    # Left shoulder - smooth anatomical curve
    ctx.curve_to(cx - neck_w * 1.8, body_top + 5 * s,
                 cx - sw * 0.7, body_top + 8 * s,
                 cx - sw + sway, body_top + 30 * s)
    # Left arm edge
    ctx.curve_to(cx - sw - 8 * s + sway, body_top + 60 * s,
                 cx - sw * 0.85, height * 0.75,
                 cx - sw * 0.80, height + 10)
    ctx.line_to(cx + sw * 0.80, height + 10)
    # Right arm edge
    ctx.curve_to(cx + sw * 0.85, height * 0.75,
                 cx + sw + 8 * s - sway, body_top + 60 * s,
                 cx + sw - sway, body_top + 30 * s)
    # Right shoulder
    ctx.curve_to(cx + sw * 0.7, body_top + 8 * s,
                 cx + neck_w * 1.8, body_top + 5 * s,
                 cx + neck_w * 1.2, body_top)
    ctx.close_path()
    ctx.fill()

    # Shoulder highlight orbs
    for side in [-1, 1]:
        _grad_ellipse(ctx, cx + side * (sw * 0.65) + sway * side, body_top + 22 * s,
                      38 * s, 26 * s, p['suit_light'], p['suit'])

    # Collar / shirt V-neck area
    ctx.set_source_rgb(*p['shirt'])
    v_depth = 60 * s
    col_w = 32 * s
    ctx.move_to(cx - col_w, body_top + 5 * s)
    ctx.curve_to(cx - col_w * 0.6, body_top + v_depth * 0.4,
                 cx - 8 * s, body_top + v_depth * 0.85,
                 cx, body_top + v_depth)
    ctx.curve_to(cx + 8 * s, body_top + v_depth * 0.85,
                 cx + col_w * 0.6, body_top + v_depth * 0.4,
                 cx + col_w, body_top + 5 * s)
    ctx.close_path()
    ctx.fill()

    # Tie with gradient
    tie_top = body_top + 14 * s
    tie_bot = body_top + v_depth - 5 * s
    pat = cairo.LinearGradient(cx, tie_top, cx, tie_bot)
    pat.add_color_stop_rgb(0, *p['tie'])
    d = 0.7
    pat.add_color_stop_rgb(1, p['tie'][0] * d, p['tie'][1] * d, p['tie'][2] * d)
    ctx.set_source(pat)
    tw = 11 * s
    ctx.move_to(cx - tw * 0.8, tie_top)
    ctx.line_to(cx - tw, tie_bot - 8 * s)
    ctx.line_to(cx, tie_bot)
    ctx.line_to(cx + tw, tie_bot - 8 * s)
    ctx.line_to(cx + tw * 0.8, tie_top)
    ctx.close_path()
    ctx.fill()
    # Tie knot
    _grad_ellipse(ctx, cx, tie_top, tw, 6 * s, p['tie'],
                  (p['tie'][0] * 0.8, p['tie'][1] * 0.8, p['tie'][2] * 0.8))

    # Lapel lines (subtle)
    ctx.set_source_rgba(1, 1, 1, 0.04)
    ctx.set_line_width(1.8 * s)
    for side in [-1, 1]:
        ctx.move_to(cx + side * col_w, body_top + 8 * s)
        ctx.curve_to(cx + side * col_w * 0.7, body_top + v_depth * 0.5,
                     cx + side * 8 * s, body_top + v_depth * 0.8,
                     cx + side * 3 * s, body_top + v_depth - 3 * s)
        ctx.stroke()

    # Suit jacket edge line
    ctx.set_source_rgba(0, 0, 0, 0.06)
    ctx.set_line_width(1.2 * s)
    for side in [-1, 1]:
        ctx.move_to(cx + side * col_w * 1.05, body_top + 2 * s)
        ctx.curve_to(cx + side * sw * 0.5, body_top + 35 * s,
                     cx + side * sw * 0.6, body_top + 70 * s,
                     cx + side * sw * 0.55, height)
        ctx.stroke()


# ===============================================================
#  ARMS / HANDS
# ===============================================================
def _draw_arms(ctx, char_name, cx, body_top, shoulder_w, width, height, p, s, gesture_phase, is_talking, frame):
    """Draw visible arms with hands at bottom of frame."""
    sw = shoulder_w
    gesture = CHAR_TRAITS[char_name]['gesture']

    for side_val in [-1, 1]:
        # Arm: from shoulder area down and slightly inward
        arm_start_x = cx + side_val * sw * 0.78
        arm_start_y = body_top + 38 * s

        if gesture == 'steeple' and not is_talking:
            hand_x = cx + side_val * 40 * s
            hand_y = height - 30 * s + gesture_phase * 3
        elif gesture == 'chin_rest' and side_val == 1 and not is_talking:
            hand_x = cx + 50 * s
            hand_y = height - 45 * s + gesture_phase * 2
        elif gesture == 'open_palm' and is_talking:
            hand_x = cx + side_val * (85 * s + abs(gesture_phase) * 8)
            hand_y = height - 40 * s + gesture_phase * 5
        elif gesture == 'thoughtful' and side_val == -1 and not is_talking:
            hand_x = cx - 50 * s
            hand_y = height - 40 * s + gesture_phase * 2
        else:
            hand_x = cx + side_val * (70 * s + gesture_phase * 2)
            hand_y = height - 25 * s + gesture_phase * 3

        # Upper arm (thick suit sleeve)
        elbow_x = (arm_start_x + hand_x) / 2 + side_val * 20 * s
        elbow_y = (arm_start_y + hand_y) / 2 + 5 * s

        # Draw arm as a filled shape (not just a line) for better volume
        ctx.save()
        arm_w = 22 * s  # half-width of arm
        fore_w = 18 * s

        # Upper arm filled shape
        pat = cairo.LinearGradient(arm_start_x - side_val * arm_w, arm_start_y,
                                   arm_start_x + side_val * arm_w, elbow_y)
        pat.add_color_stop_rgb(0, *p['suit_light'])
        pat.add_color_stop_rgb(1, *p['suit'])
        ctx.set_source(pat)

        # Left edge of upper arm
        ctx.move_to(arm_start_x - arm_w, arm_start_y)
        ctx.curve_to(arm_start_x - arm_w + side_val * 3 * s, arm_start_y + 30 * s,
                     elbow_x - fore_w, elbow_y - 10 * s,
                     elbow_x - fore_w, elbow_y)
        # Right edge back up
        ctx.line_to(elbow_x + fore_w, elbow_y)
        ctx.curve_to(elbow_x + fore_w, elbow_y - 10 * s,
                     arm_start_x + arm_w + side_val * 3 * s, arm_start_y + 30 * s,
                     arm_start_x + arm_w, arm_start_y)
        ctx.close_path()
        ctx.fill()

        # Forearm filled shape
        pat2 = cairo.LinearGradient(elbow_x, elbow_y, hand_x, hand_y)
        pat2.add_color_stop_rgb(0, *p['suit'])
        pat2.add_color_stop_rgb(1, *p['suit_light'])
        ctx.set_source(pat2)

        ctx.move_to(elbow_x - fore_w, elbow_y)
        ctx.curve_to(elbow_x - fore_w - side_val * 2 * s, elbow_y + 20 * s,
                     hand_x - fore_w * 0.8, hand_y - 15 * s,
                     hand_x - fore_w * 0.7, hand_y)
        ctx.line_to(hand_x + fore_w * 0.7, hand_y)
        ctx.curve_to(hand_x + fore_w * 0.8, hand_y - 15 * s,
                     elbow_x + fore_w - side_val * 2 * s, elbow_y + 20 * s,
                     elbow_x + fore_w, elbow_y)
        ctx.close_path()
        ctx.fill()

        # Elbow joint highlight
        _grad_ellipse(ctx, elbow_x, elbow_y, fore_w * 1.1, fore_w * 0.8,
                      p['suit_light'], p['suit'])
        ctx.restore()

        # Cuff (shirt showing at wrist)
        _fill_ellipse(ctx, hand_x, hand_y - 6 * s, fore_w * 0.85, 7 * s, p['shirt'])

        # Hand
        _draw_hand(ctx, hand_x, hand_y + 4 * s, side_val, p, s, gesture, is_talking)


def _draw_hand(ctx, hx, hy, side, p, s, gesture, is_talking):
    """Draw a simplified cartoon hand."""
    # Palm
    _grad_ellipse(ctx, hx, hy, 20 * s, 18 * s, p['skin_highlight'], p['skin_shadow'])

    # Fingers - simplified as small rounded bumps
    finger_count = 4
    for i in range(finger_count):
        angle = (i - 1.5) * 0.30 + (0.1 * side)
        fx = hx + math.sin(angle) * 17 * s
        fy = hy - math.cos(angle) * 20 * s - 3 * s
        _grad_ellipse(ctx, fx, fy, 5.5 * s, 9 * s, p['skin'], p['skin_shadow'])

    # Thumb
    tx = hx + side * 18 * s
    ty = hy - 2 * s
    ctx.save()
    ctx.translate(tx, ty)
    ctx.rotate(side * 0.5)
    ctx.scale(5 * s, 8 * s)
    ctx.set_source_rgb(*p['skin'])
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


# ===============================================================
#  NECK
# ===============================================================
def _draw_neck(ctx, cx, head_cy, head_ry, body_top, neck_w, p, s):
    # Shadow behind neck
    _soft_shadow(ctx, cx, body_top - 5 * s, neck_w * 2, 15 * s, 0.12)

    pat = cairo.LinearGradient(cx - neck_w, head_cy + head_ry * 0.5, cx + neck_w, body_top + 5 * s)
    pat.add_color_stop_rgb(0, *p['skin'])
    pat.add_color_stop_rgb(1, *p['skin_shadow'])
    ctx.set_source(pat)

    ctx.move_to(cx - neck_w, body_top + 8 * s)
    ctx.curve_to(cx - neck_w, body_top - 5 * s,
                 cx - neck_w * 0.9, head_cy + head_ry * 0.55,
                 cx, head_cy + head_ry * 0.65)
    ctx.curve_to(cx + neck_w * 0.9, head_cy + head_ry * 0.55,
                 cx + neck_w, body_top - 5 * s,
                 cx + neck_w, body_top + 8 * s)
    ctx.close_path()
    ctx.fill()


# ===============================================================
#  HEAD
# ===============================================================
def _draw_head(ctx, cx, cy, rx, ry, p, traits, s):
    # Head shadow
    _soft_shadow(ctx, cx + 4 * s, cy + 8 * s, rx * 1.05, ry * 1.05, 0.12)

    # Main head shape with radial skin gradient
    pat = cairo.RadialGradient(cx - rx * 0.25, cy - ry * 0.3, rx * 0.08,
                               cx, cy, ry * 1.05)
    pat.add_color_stop_rgb(0, *p['skin_highlight'])
    pat.add_color_stop_rgb(0.55, *p['skin'])
    pat.add_color_stop_rgb(1, *p['skin_shadow'])
    ctx.set_source(pat)

    face = traits['face_shape']
    if face == 'strong_jaw':
        _head_path_strong_jaw(ctx, cx, cy, rx, ry)
    elif face == 'round':
        _head_path_round(ctx, cx, cy, rx, ry)
    elif face == 'angular':
        _head_path_angular(ctx, cx, cy, rx, ry)
    else:  # oval
        _head_path_oval(ctx, cx, cy, rx, ry)
    ctx.fill()


def _head_path_strong_jaw(ctx, cx, cy, rx, ry):
    ctx.move_to(cx, cy - ry)
    ctx.curve_to(cx + rx * 0.85, cy - ry, cx + rx, cy - ry * 0.35, cx + rx, cy * 1.0 - cy + cy)
    ctx.curve_to(cx + rx, cy + ry * 0.35, cx + rx * 0.80, cy + ry * 0.75, cx + rx * 0.45, cy + ry * 0.92)
    ctx.curve_to(cx + rx * 0.2, cy + ry, cx, cy + ry * 1.02, cx, cy + ry * 1.02)
    ctx.curve_to(cx, cy + ry * 1.02, cx - rx * 0.2, cy + ry, cx - rx * 0.45, cy + ry * 0.92)
    ctx.curve_to(cx - rx * 0.80, cy + ry * 0.75, cx - rx, cy + ry * 0.35, cx - rx, cy)
    ctx.curve_to(cx - rx, cy - ry * 0.35, cx - rx * 0.85, cy - ry, cx, cy - ry)
    ctx.close_path()


def _head_path_round(ctx, cx, cy, rx, ry):
    _ellipse(ctx, cx, cy, rx * 1.02, ry * 0.98)


def _head_path_angular(ctx, cx, cy, rx, ry):
    ctx.move_to(cx, cy - ry)
    ctx.curve_to(cx + rx * 0.9, cy - ry * 0.95, cx + rx * 1.02, cy - ry * 0.3, cx + rx, cy + ry * 0.05)
    ctx.curve_to(cx + rx * 0.98, cy + ry * 0.45, cx + rx * 0.65, cy + ry * 0.85, cx, cy + ry)
    ctx.curve_to(cx - rx * 0.65, cy + ry * 0.85, cx - rx * 0.98, cy + ry * 0.45, cx - rx, cy + ry * 0.05)
    ctx.curve_to(cx - rx * 1.02, cy - ry * 0.3, cx - rx * 0.9, cy - ry * 0.95, cx, cy - ry)
    ctx.close_path()


def _head_path_oval(ctx, cx, cy, rx, ry):
    ctx.move_to(cx, cy - ry)
    ctx.curve_to(cx + rx * 0.82, cy - ry, cx + rx, cy - ry * 0.4, cx + rx, cy)
    ctx.curve_to(cx + rx, cy + ry * 0.4, cx + rx * 0.68, cy + ry * 0.88, cx, cy + ry)
    ctx.curve_to(cx - rx * 0.68, cy + ry * 0.88, cx - rx, cy + ry * 0.4, cx - rx, cy)
    ctx.curve_to(cx - rx, cy - ry * 0.4, cx - rx * 0.82, cy - ry, cx, cy - ry)
    ctx.close_path()


# ===============================================================
#  EARS
# ===============================================================
def _draw_ears(ctx, cx, cy, rx, ry, p, s):
    for side in [-1, 1]:
        ear_x = cx + side * rx * 0.94
        ear_y = cy + 6 * s
        _grad_ellipse(ctx, ear_x, ear_y, 11 * s, 18 * s, p['skin'], p['skin_shadow'])
        _grad_ellipse(ctx, ear_x + side * 2 * s, ear_y, 6 * s, 10 * s,
                      p['skin_shadow'], (p['skin_shadow'][0] * 0.85, p['skin_shadow'][1] * 0.85, p['skin_shadow'][2] * 0.85))


# ===============================================================
#  GLASSES
# ===============================================================
def _draw_glasses(ctx, cx, cy, rx, ry, p, s):
    eye_y = cy - ry * 0.08
    eye_gap = rx * 0.38
    lens_w = 26 * s
    lens_h = 22 * s

    ctx.set_source_rgba(0.15, 0.12, 0.10, 0.85)
    ctx.set_line_width(2.8 * s)

    for side in [-1, 1]:
        ex = cx + side * eye_gap
        _rounded_rect(ctx, ex - lens_w, eye_y - lens_h, lens_w * 2, lens_h * 2, 8 * s)
        ctx.stroke()

    # Bridge
    ctx.move_to(cx - eye_gap + lens_w, eye_y - 2 * s)
    ctx.curve_to(cx - 5 * s, eye_y - 8 * s, cx + 5 * s, eye_y - 8 * s, cx + eye_gap - lens_w, eye_y - 2 * s)
    ctx.stroke()

    # Temple arms
    for side in [-1, 1]:
        ex = cx + side * eye_gap
        ctx.move_to(ex + side * lens_w, eye_y - 3 * s)
        ctx.line_to(cx + side * rx * 0.96, eye_y + 2 * s)
        ctx.stroke()

    # Lens glare
    for side in [-1, 1]:
        ex = cx + side * eye_gap
        ctx.set_source_rgba(1, 1, 1, 0.06)
        _ellipse(ctx, ex - 5 * s, eye_y - 6 * s, lens_w * 0.5, lens_h * 0.4)
        ctx.fill()


# ===============================================================
#  EYES
# ===============================================================
def _draw_eyes(ctx, cx, cy, head_rx, head_ry, p, traits, s, blink, eye_squint, is_talking, frame):
    eye_y = cy - head_ry * 0.08
    eye_gap = head_rx * 0.38
    eye_w = 22 * s
    eye_h = 26 * s

    for side in [-1, 1]:
        ex = cx + side * eye_gap

        if blink:
            ctx.set_source_rgb(*p['skin_shadow'])
            ctx.set_line_width(2.8 * s)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(ex - eye_w, eye_y)
            ctx.curve_to(ex - eye_w * 0.3, eye_y + 5 * s, ex + eye_w * 0.3, eye_y + 5 * s, ex + eye_w, eye_y)
            ctx.stroke()
            continue

        actual_h = eye_h * (1 - eye_squint)

        # Eye white
        _grad_ellipse(ctx, ex, eye_y, eye_w, actual_h, (0.99, 0.99, 1.0), (0.91, 0.90, 0.93))

        # Iris
        look_x = side * 3 * s if is_talking else 0
        ir = 13 * s
        pat = cairo.RadialGradient(ex + look_x - 2 * s, eye_y - 3 * s, ir * 0.08,
                                   ex + look_x, eye_y, ir)
        pat.add_color_stop_rgb(0, min(1, p['iris'][0] * 1.4), min(1, p['iris'][1] * 1.4), min(1, p['iris'][2] * 1.4))
        pat.add_color_stop_rgb(0.6, *p['iris'])
        pat.add_color_stop_rgb(1, p['iris'][0] * 0.45, p['iris'][1] * 0.45, p['iris'][2] * 0.45)
        ctx.set_source(pat)
        ctx.arc(ex + look_x, eye_y, ir, 0, 2 * math.pi)
        ctx.fill()

        # Pupil
        ctx.set_source_rgb(0.03, 0.03, 0.05)
        ctx.arc(ex + look_x, eye_y, 6.5 * s, 0, 2 * math.pi)
        ctx.fill()

        # Primary highlight
        ctx.set_source_rgba(1, 1, 1, 0.95)
        ctx.arc(ex + look_x - 4 * s, eye_y - 6 * s, 4 * s, 0, 2 * math.pi)
        ctx.fill()
        # Secondary highlight
        ctx.set_source_rgba(1, 1, 1, 0.45)
        ctx.arc(ex + look_x + 3 * s, eye_y + 3 * s, 2 * s, 0, 2 * math.pi)
        ctx.fill()

        # Upper eyelid line
        ctx.set_source_rgba(p['hair'][0] * 0.5, p['hair'][1] * 0.5, p['hair'][2] * 0.5, 0.65)
        ctx.set_line_width(2.8 * s)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(ex - eye_w - 2 * s, eye_y + 2 * s)
        ctx.curve_to(ex - eye_w * 0.4, eye_y - actual_h - 3 * s,
                     ex + eye_w * 0.4, eye_y - actual_h - 3 * s,
                     ex + eye_w + 2 * s, eye_y + 2 * s)
        ctx.stroke()

        # Lower lash line (subtle)
        ctx.set_source_rgba(p['skin_shadow'][0], p['skin_shadow'][1], p['skin_shadow'][2], 0.25)
        ctx.set_line_width(1.5 * s)
        ctx.move_to(ex - eye_w, eye_y)
        ctx.curve_to(ex - eye_w * 0.3, eye_y + actual_h * 0.7,
                     ex + eye_w * 0.3, eye_y + actual_h * 0.7,
                     ex + eye_w, eye_y)
        ctx.stroke()


# ===============================================================
#  EYEBROWS
# ===============================================================
def _draw_eyebrows(ctx, cx, cy, head_rx, p, traits, s, is_talking):
    eye_y = cy - head_rx * 0.08 / 0.82 * 0.08  # approximate
    eye_gap = head_rx * 0.38
    brow_y_base = cy - head_rx * 0.08 / 0.82 - 28 * s  # above eyes

    lift = -4 * s if is_talking else 0
    style = traits['brow_style']

    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(4.5 * s)
    ctx.set_source_rgb(p['hair'][0] * 0.55, p['hair'][1] * 0.55, p['hair'][2] * 0.55)

    for side in [-1, 1]:
        bx = cx + side * eye_gap
        by = brow_y_base + lift

        if style == 'confident':
            ctx.move_to(bx - 18 * s, by + 3 * s)
            ctx.curve_to(bx - 6 * s, by - 5 * s, bx + 6 * s, by - 5 * s, bx + 18 * s, by + 1 * s)
        elif style == 'curious':
            inner_lift = -3 * s if side == 1 else 0
            ctx.move_to(bx - 18 * s, by + 2 * s + inner_lift)
            ctx.curve_to(bx - 6 * s, by - 6 * s, bx + 6 * s, by - 6 * s, bx + 18 * s, by + 4 * s - inner_lift)
        elif style == 'expressive':
            extra = -5 * s if is_talking else 0
            ctx.move_to(bx - 20 * s, by + 5 * s)
            ctx.curve_to(bx - 8 * s, by - 6 * s + extra, bx + 8 * s, by - 6 * s + extra, bx + 20 * s, by + 2 * s)
        else:  # calm
            ctx.move_to(bx - 17 * s, by + 1 * s)
            ctx.curve_to(bx - 5 * s, by - 3 * s, bx + 5 * s, by - 3 * s, bx + 17 * s, by + 1 * s)
        ctx.stroke()


# ===============================================================
#  NOSE
# ===============================================================
def _draw_nose(ctx, cx, cy, ry, p, s, char_name):
    nose_y = cy + ry * 0.20
    ctx.set_source_rgba(p['skin_shadow'][0], p['skin_shadow'][1], p['skin_shadow'][2], 0.40)
    ctx.set_line_width(2.2 * s)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)

    if char_name == 'kah':
        # Strong defined nose
        ctx.move_to(cx + 1 * s, cy - ry * 0.05)
        ctx.curve_to(cx + 4 * s, nose_y - 10 * s, cx + 10 * s, nose_y - 2 * s, cx + 8 * s, nose_y + 3 * s)
        ctx.stroke()
        ctx.move_to(cx + 8 * s, nose_y + 3 * s)
        ctx.curve_to(cx + 3 * s, nose_y + 6 * s, cx - 3 * s, nose_y + 6 * s, cx - 6 * s, nose_y + 3 * s)
        ctx.stroke()
    elif char_name == 'jim':
        # Upturned nose
        ctx.move_to(cx, cy - ry * 0.02)
        ctx.curve_to(cx + 3 * s, nose_y - 5 * s, cx + 9 * s, nose_y, cx + 7 * s, nose_y + 5 * s)
        ctx.stroke()
        _fill_ellipse_a(ctx, cx, nose_y + 4 * s, 10 * s, 5 * s,
                        p['skin_shadow'][0], p['skin_shadow'][1], p['skin_shadow'][2], 0.2)
    else:
        # Default soft nose
        ctx.move_to(cx, cy - ry * 0.03)
        ctx.curve_to(cx + 2 * s, nose_y - 8 * s, cx + 8 * s, nose_y - 2 * s, cx + 6 * s, nose_y + 3 * s)
        ctx.stroke()
        ctx.move_to(cx + 6 * s, nose_y + 3 * s)
        ctx.curve_to(cx + 2 * s, nose_y + 6 * s, cx - 2 * s, nose_y + 6 * s, cx - 5 * s, nose_y + 3 * s)
        ctx.stroke()


# ===============================================================
#  BEARD
# ===============================================================
def _draw_beard(ctx, cx, cy, rx, ry, p, s, char_name):
    if char_name == 'scopey':
        # 5 o'clock shadow / short beard
        ctx.set_source_rgba(p['hair'][0], p['hair'][1], p['hair'][2], 0.18)
        ctx.move_to(cx - rx * 0.55, cy + ry * 0.25)
        ctx.curve_to(cx - rx * 0.60, cy + ry * 0.6, cx - rx * 0.40, cy + ry * 0.85, cx, cy + ry * 0.92)
        ctx.curve_to(cx + rx * 0.40, cy + ry * 0.85, cx + rx * 0.60, cy + ry * 0.6, cx + rx * 0.55, cy + ry * 0.25)
        ctx.close_path()
        ctx.fill()
    elif char_name == 'raj':
        # Neat trimmed beard
        ctx.set_source_rgba(p['hair'][0], p['hair'][1], p['hair'][2], 0.25)
        ctx.move_to(cx - rx * 0.58, cy + ry * 0.20)
        ctx.curve_to(cx - rx * 0.62, cy + ry * 0.55, cx - rx * 0.45, cy + ry * 0.90, cx, cy + ry * 0.98)
        ctx.curve_to(cx + rx * 0.45, cy + ry * 0.90, cx + rx * 0.62, cy + ry * 0.55, cx + rx * 0.58, cy + ry * 0.20)
        ctx.close_path()
        ctx.fill()
        # Mustache accent
        ctx.set_source_rgba(p['hair'][0], p['hair'][1], p['hair'][2], 0.20)
        for side in [-1, 1]:
            ctx.move_to(cx, cy + ry * 0.28)
            ctx.curve_to(cx + side * 8 * s, cy + ry * 0.26,
                         cx + side * 18 * s, cy + ry * 0.30,
                         cx + side * 22 * s, cy + ry * 0.35)
            ctx.curve_to(cx + side * 18 * s, cy + ry * 0.34,
                         cx + side * 8 * s, cy + ry * 0.32,
                         cx, cy + ry * 0.32)
            ctx.fill()


# ===============================================================
#  HAIR
# ===============================================================
def _draw_hair_behind(ctx, name, cx, cy, rx, ry, p, s):
    ctx.set_source_rgb(*p['hair'])
    if name == 'raj':
        for side in [-1, 1]:
            ctx.move_to(cx + side * rx * 0.88, cy - ry * 0.45)
            ctx.curve_to(cx + side * rx * 1.18, cy - ry * 0.25,
                         cx + side * rx * 1.22, cy + ry * 0.35,
                         cx + side * rx * 1.02, cy + ry * 0.55)
            ctx.curve_to(cx + side * rx * 0.98, cy + ry * 0.25,
                         cx + side * rx * 1.05, cy - ry * 0.05,
                         cx + side * rx * 0.88, cy - ry * 0.45)
            ctx.fill()
    elif name == 'jim':
        # Slight volume behind
        for side in [-1, 1]:
            ctx.move_to(cx + side * rx * 0.90, cy - ry * 0.55)
            ctx.curve_to(cx + side * rx * 1.08, cy - ry * 0.35,
                         cx + side * rx * 1.10, cy + ry * 0.10,
                         cx + side * rx * 0.95, cy + ry * 0.20)
            ctx.curve_to(cx + side * rx * 0.92, cy + ry * 0.0,
                         cx + side * rx * 0.95, cy - ry * 0.3,
                         cx + side * rx * 0.90, cy - ry * 0.55)
            ctx.fill()


def _draw_hair_front(ctx, name, cx, cy, rx, ry, p, s):
    pat = cairo.LinearGradient(cx - rx, cy - ry, cx + rx, cy - ry * 0.2)
    pat.add_color_stop_rgb(0, *p['hair'])
    pat.add_color_stop_rgb(0.4, *p['hair_highlight'])
    pat.add_color_stop_rgb(1, *p['hair'])
    ctx.set_source(pat)

    if name == 'kah':
        # Neat swept-back executive hair
        ctx.move_to(cx - rx * 0.96, cy - ry * 0.15)
        ctx.curve_to(cx - rx * 1.04, cy - ry * 0.72, cx - rx * 0.5, cy - ry * 1.14, cx, cy - ry * 1.16)
        ctx.curve_to(cx + rx * 0.5, cy - ry * 1.14, cx + rx * 1.04, cy - ry * 0.68, cx + rx * 0.96, cy - ry * 0.12)
        ctx.curve_to(cx + rx * 0.82, cy - ry * 0.45, cx + rx * 0.3, cy - ry * 0.68, cx, cy - ry * 0.70)
        ctx.curve_to(cx - rx * 0.3, cy - ry * 0.68, cx - rx * 0.82, cy - ry * 0.45, cx - rx * 0.96, cy - ry * 0.15)
        ctx.fill()
        # Side part highlight
        ctx.set_source_rgba(*p['hair_highlight'], 0.4)
        ctx.move_to(cx - rx * 0.3, cy - ry * 0.95)
        ctx.curve_to(cx - rx * 0.1, cy - ry * 1.05, cx + rx * 0.2, cy - ry * 1.0, cx + rx * 0.4, cy - ry * 0.88)
        ctx.curve_to(cx + rx * 0.2, cy - ry * 0.92, cx - rx * 0.05, cy - ry * 0.95, cx - rx * 0.3, cy - ry * 0.90)
        ctx.close_path()
        ctx.fill()

    elif name == 'scopey':
        # Messy short hair with texture
        ctx.move_to(cx - rx * 0.94, cy - ry * 0.12)
        ctx.curve_to(cx - rx * 1.02, cy - ry * 0.78, cx - rx * 0.6, cy - ry * 1.18, cx - rx * 0.1, cy - ry * 1.22)
        ctx.curve_to(cx + rx * 0.18, cy - ry * 1.28, cx + rx * 0.55, cy - ry * 1.20, cx + rx * 0.82, cy - ry * 1.12)
        ctx.curve_to(cx + rx * 1.02, cy - ry * 0.78, cx + rx * 1.0, cy - ry * 0.38, cx + rx * 0.94, cy - ry * 0.12)
        ctx.curve_to(cx + rx * 0.78, cy - ry * 0.42, cx + rx * 0.22, cy - ry * 0.62, cx, cy - ry * 0.65)
        ctx.curve_to(cx - rx * 0.22, cy - ry * 0.62, cx - rx * 0.78, cy - ry * 0.42, cx - rx * 0.94, cy - ry * 0.12)
        ctx.fill()
        # Messy tufts
        ctx.set_source_rgb(*p['hair'])
        for (ox, oy, angle, sz) in [(-0.3, -1.22, -0.3, 10), (0.1, -1.28, 0.1, 12), (0.45, -1.18, 0.4, 9)]:
            tx, ty = cx + rx * ox, cy + ry * oy
            ctx.save()
            ctx.translate(tx, ty)
            ctx.rotate(angle)
            ctx.move_to(-sz * s * 0.5, 0)
            ctx.curve_to(-sz * s * 0.3, -sz * s * 1.2, sz * s * 0.3, -sz * s * 1.2, sz * s * 0.5, 0)
            ctx.close_path()
            ctx.fill()
            ctx.restore()

    elif name == 'jim':
        # Styled pompadour - energetic
        ctx.move_to(cx - rx * 0.92, cy - ry * 0.12)
        ctx.curve_to(cx - rx * 1.06, cy - ry * 0.82, cx - rx * 0.5, cy - ry * 1.22, cx, cy - ry * 1.30)
        ctx.curve_to(cx + rx * 0.62, cy - ry * 1.24, cx + rx * 1.06, cy - ry * 0.82, cx + rx * 0.92, cy - ry * 0.12)
        ctx.curve_to(cx + rx * 0.78, cy - ry * 0.48, cx + rx * 0.3, cy - ry * 0.68, cx, cy - ry * 0.70)
        ctx.curve_to(cx - rx * 0.3, cy - ry * 0.68, cx - rx * 0.78, cy - ry * 0.48, cx - rx * 0.92, cy - ry * 0.12)
        ctx.fill()
        # Volume highlight on top
        ctx.set_source_rgba(*p['hair_highlight'], 0.45)
        ctx.move_to(cx - rx * 0.25, cy - ry * 1.02)
        ctx.curve_to(cx - rx * 0.05, cy - ry * 1.35, cx + rx * 0.45, cy - ry * 1.30, cx + rx * 0.35, cy - ry * 1.02)
        ctx.curve_to(cx + rx * 0.15, cy - ry * 1.18, cx - rx * 0.1, cy - ry * 1.18, cx - rx * 0.25, cy - ry * 1.02)
        ctx.fill()

    elif name == 'raj':
        # Thick wavy hair
        ctx.move_to(cx - rx * 0.97, cy - ry * 0.12)
        ctx.curve_to(cx - rx * 1.10, cy - ry * 0.88, cx - rx * 0.58, cy - ry * 1.24, cx, cy - ry * 1.28)
        ctx.curve_to(cx + rx * 0.58, cy - ry * 1.24, cx + rx * 1.10, cy - ry * 0.88, cx + rx * 0.97, cy - ry * 0.12)
        ctx.curve_to(cx + rx * 0.82, cy - ry * 0.48, cx + rx * 0.32, cy - ry * 0.72, cx, cy - ry * 0.75)
        ctx.curve_to(cx - rx * 0.32, cy - ry * 0.72, cx - rx * 0.82, cy - ry * 0.48, cx - rx * 0.97, cy - ry * 0.12)
        ctx.fill()
        # Wave texture
        ctx.set_source_rgba(*p['hair_highlight'], 0.3)
        for i in range(3):
            ox = -0.3 + i * 0.3
            ctx.move_to(cx + rx * ox, cy - ry * 0.95)
            ctx.curve_to(cx + rx * (ox + 0.1), cy - ry * 1.15,
                         cx + rx * (ox + 0.2), cy - ry * 1.10,
                         cx + rx * (ox + 0.3), cy - ry * 0.90)
            ctx.curve_to(cx + rx * (ox + 0.2), cy - ry * 1.02,
                         cx + rx * (ox + 0.1), cy - ry * 1.05,
                         cx + rx * ox, cy - ry * 0.95)
            ctx.fill()


# ===============================================================
#  MOUTH
# ===============================================================
def _draw_mouth(ctx, cx, cy, shape, s, p):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    lip_c = p['lip']

    if shape == 'X' or shape is None:
        # Closed - gentle smile
        ctx.set_source_rgba(*lip_c, 0.65)
        ctx.set_line_width(2.8 * s)
        ctx.move_to(cx - 24 * s, cy)
        ctx.curve_to(cx - 10 * s, cy + 5 * s, cx + 10 * s, cy + 5 * s, cx + 24 * s, cy)
        ctx.stroke()

    elif shape in ('A', 'G', 'H'):
        w, h = (16, 11) if shape == 'A' else (20, 16)
        # Dark mouth interior
        pat = cairo.RadialGradient(cx, cy + 2 * s, 2 * s, cx, cy + 2 * s, h * s)
        pat.add_color_stop_rgb(0, 0.12, 0.02, 0.04)
        pat.add_color_stop_rgb(1, 0.22, 0.06, 0.08)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 2 * s, w * s, h * s)
        ctx.fill()
        # Lip outline
        ctx.set_source_rgba(*lip_c, 0.55)
        ctx.set_line_width(2.5 * s)
        _ellipse(ctx, cx, cy + 2 * s, w * s, h * s)
        ctx.stroke()

    elif shape == 'B':
        # Closed consonant - pressed lips
        ctx.set_source_rgba(*lip_c, 0.75)
        ctx.set_line_width(3.5 * s)
        ctx.move_to(cx - 26 * s, cy)
        ctx.line_to(cx + 26 * s, cy)
        ctx.stroke()

    elif shape == 'C':
        # Round "oh"
        ow, oh = 17 * s, 20 * s
        pat = cairo.RadialGradient(cx, cy + 3 * s, 2 * s, cx, cy + 3 * s, oh)
        pat.add_color_stop_rgb(0, 0.10, 0.02, 0.04)
        pat.add_color_stop_rgb(1, 0.20, 0.05, 0.07)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 3 * s, ow, oh)
        ctx.fill()
        # Teeth (top row)
        ctx.set_source_rgba(0.96, 0.94, 0.91, 0.88)
        ctx.rectangle(cx - 11 * s, cy - oh + 8 * s, 22 * s, 9 * s)
        ctx.fill()
        # Lip ring
        ctx.set_source_rgba(*lip_c, 0.50)
        ctx.set_line_width(2.8 * s)
        _ellipse(ctx, cx, cy + 3 * s, ow, oh)
        ctx.stroke()

    elif shape == 'D':
        # Wide open "ah"
        ow, oh = 24 * s, 22 * s
        pat = cairo.RadialGradient(cx, cy + 4 * s, 2 * s, cx, cy + 4 * s, oh)
        pat.add_color_stop_rgb(0, 0.08, 0.01, 0.03)
        pat.add_color_stop_rgb(1, 0.18, 0.04, 0.06)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 4 * s, ow, oh)
        ctx.fill()
        # Top teeth
        ctx.set_source_rgba(0.96, 0.94, 0.91, 0.90)
        ctx.rectangle(cx - 15 * s, cy - oh + 10 * s, 30 * s, 9 * s)
        ctx.fill()
        # Tongue
        ctx.set_source_rgb(0.70, 0.35, 0.35)
        _ellipse(ctx, cx, cy + 15 * s, 15 * s, 9 * s)
        ctx.fill()
        # Lip
        ctx.set_source_rgba(*lip_c, 0.50)
        ctx.set_line_width(2.8 * s)
        _ellipse(ctx, cx, cy + 4 * s, ow, oh)
        ctx.stroke()

    elif shape == 'E':
        # Wide "ee" grin
        ow, oh = 30 * s, 13 * s
        pat = cairo.RadialGradient(cx, cy + 2 * s, 2 * s, cx, cy + 2 * s, oh)
        pat.add_color_stop_rgb(0, 0.10, 0.02, 0.04)
        pat.add_color_stop_rgb(1, 0.20, 0.05, 0.07)
        ctx.set_source(pat)
        _ellipse(ctx, cx, cy + 2 * s, ow, oh)
        ctx.fill()
        # Teeth
        ctx.set_source_rgba(0.96, 0.94, 0.91, 0.88)
        ctx.rectangle(cx - 20 * s, cy - 7 * s, 40 * s, 7 * s)
        ctx.fill()
        # Lip outline
        ctx.set_source_rgba(*lip_c, 0.45)
        ctx.set_line_width(2.5 * s)
        _ellipse(ctx, cx, cy + 2 * s, ow, oh)
        ctx.stroke()

    elif shape == 'F':
        # Teeth on lip (f/v sounds)
        ctx.set_source_rgba(*lip_c, 0.6)
        ctx.set_line_width(2.8 * s)
        ctx.move_to(cx - 24 * s, cy + 3 * s)
        ctx.line_to(cx + 24 * s, cy + 3 * s)
        ctx.stroke()
        # Upper teeth
        ctx.set_source_rgba(0.96, 0.94, 0.91, 0.85)
        ctx.rectangle(cx - 13 * s, cy - 6 * s, 26 * s, 7 * s)
        ctx.fill()


# ===============================================================
#  MAIN / TEST
# ===============================================================
if __name__ == '__main__':
    import os
    out = os.path.join(os.path.dirname(__file__), 'test_vector_v3')
    os.makedirs(out, exist_ok=True)

    for name in ['kah', 'scopey', 'jim', 'raj']:
        for shape in ['X', 'C', 'D']:
            img = draw_character(name, 500, 700, frame=15, mouth_shape=shape, is_talking=(shape != 'X'))
            bg = Image.new('RGBA', (500, 700), (18, 16, 24, 255))
            bg = Image.alpha_composite(bg, img)
            bg.convert('RGB').save(os.path.join(out, f'{name}_{shape}.png'))
            print(f'  saved {name}_{shape}.png')

    print(f'\nAll saved to {out}/')
