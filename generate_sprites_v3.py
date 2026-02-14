"""
Generate podcast-style character sprites - more human, sitting at desk with mics.
Upper body only, like a podcast camera angle.
"""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()
screen = pygame.display.set_mode((1, 1))

SPRITE_W, SPRITE_H = 250, 350

# Character configs - podcast host vibes
CHARS = {
    'char1': {  # Blue - the main host (Joe Rogan type)
        'skin': (210, 175, 140),
        'skin_shadow': (185, 150, 115),
        'hair': (60, 45, 30),  # Dark brown/shaved
        'shirt': (40, 40, 45),  # Dark henley
        'shirt_accent': (55, 55, 60),
        'eye_color': (80, 110, 60),  # Green-brown
        'has_beard': True,
        'beard_color': (70, 55, 40),
    },
    'char2': {  # Red - the guest (animated, expressive)
        'skin': (190, 150, 120),
        'skin_shadow': (165, 125, 95),
        'hair': (30, 30, 35),  # Black
        'shirt': (45, 25, 25),  # Dark red/maroon hoodie
        'shirt_accent': (65, 35, 35),
        'eye_color': (60, 40, 20),  # Dark brown
        'has_beard': False,
        'beard_color': None,
    },
}

# Mouth shapes define how open the mouth is
MOUTHS = {
    'A': {'open': 0, 'wide': 0},      # Closed
    'B': {'open': 3, 'wide': 8},      # Slightly open
    'C': {'open': 8, 'wide': 12},     # Medium open
    'D': {'open': 14, 'wide': 16},    # Wide open
    'E': {'open': 5, 'wide': 14},     # Wide but not tall (ee)
    'F': {'open': 2, 'wide': 6},      # Tight (f/v)
}

def draw_character(char_cfg, mouth_key, facing='right'):
    surf = pygame.Surface((SPRITE_W, SPRITE_H), pygame.SRCALPHA)
    cx, cy = SPRITE_W // 2, 100  # Head center
    
    skin = char_cfg['skin']
    shadow = char_cfg['skin_shadow']
    hair = char_cfg['hair']
    shirt = char_cfg['shirt']
    shirt_acc = char_cfg['shirt_accent']
    mouth = MOUTHS[mouth_key]
    
    # === BODY / SHIRT (upper body, podcast framing) ===
    # Shoulders and torso
    body_top = 175
    # Shoulders
    pygame.draw.ellipse(surf, shirt, (25, body_top, 200, 120))
    # Torso
    pygame.draw.rect(surf, shirt, (50, body_top + 40, 150, SPRITE_H - body_top - 40))
    # Collar / neckline
    pygame.draw.ellipse(surf, shadow, (95, body_top - 5, 60, 30))
    # Shirt wrinkles
    pygame.draw.line(surf, shirt_acc, (90, body_top + 60), (100, body_top + 120), 1)
    pygame.draw.line(surf, shirt_acc, (160, body_top + 60), (150, body_top + 120), 1)
    pygame.draw.line(surf, shirt_acc, (125, body_top + 50), (125, body_top + 110), 1)
    
    # === NECK ===
    pygame.draw.rect(surf, skin, (105, 155, 40, 30))
    pygame.draw.rect(surf, shadow, (115, 155, 20, 30))
    
    # === HEAD ===
    # Head shape - slightly wider, more realistic proportions
    pygame.draw.ellipse(surf, skin, (cx - 55, cy - 60, 110, 130))
    # Shadow on one side
    shadow_surf = pygame.Surface((110, 130), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surf, (*shadow, 60), (55, 0, 55, 130))
    surf.blit(shadow_surf, (cx - 55, cy - 60))
    
    # === HAIR ===
    if char_cfg == CHARS['char1']:
        # Buzzcut / short hair - just darken top of head
        hair_surf = pygame.Surface((100, 50), pygame.SRCALPHA)
        pygame.draw.ellipse(hair_surf, (*hair, 180), (0, 0, 100, 60))
        surf.blit(hair_surf, (cx - 50, cy - 62))
    else:
        # Messy medium hair
        pygame.draw.ellipse(surf, hair, (cx - 58, cy - 68, 116, 70))
        # Hair tufts
        for dx in [-40, -20, 0, 20, 35]:
            pygame.draw.ellipse(surf, hair, (cx + dx - 12, cy - 72, 24, 25))
        # Side hair
        pygame.draw.ellipse(surf, hair, (cx - 60, cy - 50, 25, 50))
        pygame.draw.ellipse(surf, hair, (cx + 35, cy - 50, 25, 50))
    
    # === EARS ===
    pygame.draw.ellipse(surf, skin, (cx - 58, cy - 10, 18, 25))
    pygame.draw.ellipse(surf, skin, (cx + 40, cy - 10, 18, 25))
    pygame.draw.ellipse(surf, shadow, (cx - 54, cy - 5, 10, 15))
    pygame.draw.ellipse(surf, shadow, (cx + 44, cy - 5, 10, 15))
    
    # === EYEBROWS ===
    brow_y = cy - 20
    # Slightly furrowed for intense podcast look
    pygame.draw.line(surf, hair, (cx - 35, brow_y + 2), (cx - 12, brow_y - 1), 3)
    pygame.draw.line(surf, hair, (cx + 12, brow_y - 1), (cx + 35, brow_y + 2), 3)
    
    # === EYES ===
    eye_y = cy - 8
    for ex in [cx - 22, cx + 14]:
        # White
        pygame.draw.ellipse(surf, (240, 240, 240), (ex, eye_y, 20, 12))
        # Iris
        pygame.draw.ellipse(surf, char_cfg['eye_color'], (ex + 6, eye_y + 1, 10, 10))
        # Pupil
        pygame.draw.ellipse(surf, (15, 15, 15), (ex + 8, eye_y + 3, 6, 6))
        # Highlight
        pygame.draw.ellipse(surf, (255, 255, 255), (ex + 10, eye_y + 2, 3, 3))
        # Eyelid line
        pygame.draw.arc(surf, shadow, (ex - 1, eye_y - 2, 22, 14), 0.3, 2.8, 2)
    
    # === NOSE ===
    nose_y = cy + 10
    pygame.draw.line(surf, shadow, (cx, nose_y - 5), (cx - 3, nose_y + 8), 2)
    pygame.draw.ellipse(surf, shadow, (cx - 7, nose_y + 5, 14, 8))
    
    # === BEARD (if applicable) ===
    if char_cfg.get('has_beard') and char_cfg['beard_color']:
        bc = char_cfg['beard_color']
        beard_surf = pygame.Surface((80, 50), pygame.SRCALPHA)
        pygame.draw.ellipse(beard_surf, (*bc, 120), (0, 0, 80, 50))
        surf.blit(beard_surf, (cx - 40, cy + 15))
        # Jaw line beard
        pygame.draw.arc(surf, (*bc, 100), (cx - 45, cy - 10, 90, 80), 4.0, 5.4, 4)
    
    # === MOUTH ===
    mouth_y = cy + 30
    mo = mouth['open']
    mw = mouth['wide']
    
    if mo == 0:
        # Closed - slight smirk
        pygame.draw.line(surf, (120, 60, 60), (cx - 12, mouth_y), (cx + 12, mouth_y), 2)
    else:
        # Open mouth
        pygame.draw.ellipse(surf, (80, 30, 30), (cx - mw, mouth_y - mo//2, mw * 2, mo))
        # Inner mouth darkness
        if mo > 5:
            pygame.draw.ellipse(surf, (40, 15, 15), (cx - mw + 3, mouth_y - mo//2 + 2, mw * 2 - 6, mo - 4))
        # Teeth on wider openings
        if mo > 10:
            pygame.draw.rect(surf, (230, 230, 230), (cx - mw + 4, mouth_y - mo//2 + 1, mw * 2 - 8, 4))
    
    # === MICROPHONE (podcast essential!) ===
    mic_x = cx + 50 if facing == 'right' else cx - 65
    mic_y = cy + 50
    # Mic arm
    pygame.draw.line(surf, (60, 60, 65), (mic_x, mic_y + 60), (mic_x, mic_y - 10), 3)
    pygame.draw.line(surf, (60, 60, 65), (mic_x, mic_y - 10), (mic_x - 15, mic_y - 30), 3)
    # Mic head (SM7B style - rectangular)
    pygame.draw.rect(surf, (50, 50, 55), (mic_x - 25, mic_y - 50, 22, 35), border_radius=5)
    pygame.draw.rect(surf, (70, 70, 75), (mic_x - 23, mic_y - 48, 18, 31), border_radius=4)
    # Mic grille lines
    for gy in range(mic_y - 45, mic_y - 20, 3):
        pygame.draw.line(surf, (55, 55, 60), (mic_x - 22, gy), (mic_x - 6, gy), 1)
    
    return surf

# Generate all sprites
for char_name, cfg in CHARS.items():
    out_dir = f'sprites/{char_name}'
    os.makedirs(out_dir, exist_ok=True)
    for mouth_key in MOUTHS:
        facing = 'right' if char_name == 'char1' else 'left'
        sprite = draw_character(cfg, mouth_key, facing)
        path = f'{out_dir}/mouth_{mouth_key}.png'
        pygame.image.save(sprite, path)
        print(f"Saved {path}", flush=True)

print("Done! Podcast-style sprites generated.", flush=True)
