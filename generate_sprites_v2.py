"""
Generate improved character sprites with better animations.
More detailed characters with eyebrows, hair, expressions, and stage design.
"""
import os
import sys
import math

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()

SPRITE_W, SPRITE_H = 200, 300
MOUTH_SHAPES = ['A', 'B', 'C', 'D', 'E', 'F']

CHARACTERS = {
    'char1': {
        'body': (50, 100, 200),
        'body_dark': (35, 70, 150),
        'skin': (255, 220, 185),
        'skin_shadow': (235, 195, 160),
        'eye': (40, 40, 40),
        'hair': (60, 40, 20),
        'shirt': (70, 130, 230),
        'collar': (90, 150, 240),
        'blush': (255, 180, 170),
        'name': 'Blue'
    },
    'char2': {
        'body': (200, 50, 50),
        'body_dark': (150, 35, 35),
        'skin': (240, 200, 170),
        'skin_shadow': (220, 175, 145),
        'eye': (40, 40, 40),
        'hair': (40, 30, 25),
        'shirt': (230, 70, 70),
        'collar': (240, 90, 90),
        'blush': (255, 170, 160),
        'name': 'Red'
    }
}

MOUTH_DEFS = {
    'A': {'w': 22, 'h': 3, 'open': False},
    'B': {'w': 24, 'h': 10, 'open': True},
    'C': {'w': 30, 'h': 16, 'open': True},
    'D': {'w': 32, 'h': 22, 'open': True},
    'E': {'w': 20, 'h': 16, 'open': True},
    'F': {'w': 16, 'h': 14, 'open': True},
}


def draw_character(surface, colors, mouth_shape):
    w, h = SPRITE_W, SPRITE_H
    surface.fill((0, 0, 0, 0))
    cx = w // 2

    # === BODY ===
    # Shirt body with slight taper
    body_points = [
        (cx - 45, 165), (cx + 45, 165),  # shoulders
        (cx + 40, 290), (cx - 40, 290),   # bottom
    ]
    pygame.draw.polygon(surface, colors['shirt'], body_points)
    
    # Collar / neckline
    pygame.draw.arc(surface, colors['collar'], 
                    pygame.Rect(cx - 20, 155, 40, 25), 
                    3.14, 6.28, 3)
    
    # Shoulders (rounded)
    pygame.draw.circle(surface, colors['shirt'], (cx - 42, 175), 12)
    pygame.draw.circle(surface, colors['shirt'], (cx + 42, 175), 12)
    
    # === NECK ===
    pygame.draw.rect(surface, colors['skin'], pygame.Rect(cx - 12, 148, 24, 22))
    
    # === HEAD ===
    head_cy = 105
    head_rx, head_ry = 52, 56
    
    # Head shadow (slightly offset)
    pygame.draw.ellipse(surface, colors['skin_shadow'],
                       pygame.Rect(cx - head_rx + 2, head_cy - head_ry + 2, 
                                   head_rx * 2, head_ry * 2))
    # Main head
    pygame.draw.ellipse(surface, colors['skin'],
                       pygame.Rect(cx - head_rx, head_cy - head_ry, 
                                   head_rx * 2, head_ry * 2))
    
    # === HAIR ===
    # Top of head hair
    hair_rect = pygame.Rect(cx - 50, head_cy - 58, 100, 40)
    pygame.draw.ellipse(surface, colors['hair'], hair_rect)
    # Side tufts
    pygame.draw.circle(surface, colors['hair'], (cx - 45, head_cy - 30), 15)
    pygame.draw.circle(surface, colors['hair'], (cx + 45, head_cy - 30), 15)
    
    # === EYEBROWS ===
    brow_y = head_cy - 18
    # Left eyebrow (slightly angled for expression)
    pygame.draw.line(surface, colors['hair'], 
                    (cx - 28, brow_y - 2), (cx - 10, brow_y), 3)
    # Right eyebrow
    pygame.draw.line(surface, colors['hair'],
                    (cx + 10, brow_y), (cx + 28, brow_y - 2), 3)
    
    # === EYES ===
    eye_y = head_cy - 8
    for ex in [-18, 18]:
        # Eye white
        pygame.draw.ellipse(surface, (255, 255, 255),
                           pygame.Rect(cx + ex - 13, eye_y - 10, 26, 20))
        # Eye outline
        pygame.draw.ellipse(surface, (80, 80, 80),
                           pygame.Rect(cx + ex - 13, eye_y - 10, 26, 20), 2)
        # Iris
        pygame.draw.circle(surface, (60, 100, 160), (cx + ex + 2, eye_y), 7)
        # Pupil
        pygame.draw.circle(surface, colors['eye'], (cx + ex + 2, eye_y), 4)
        # Highlight
        pygame.draw.circle(surface, (255, 255, 255), (cx + ex, eye_y - 3), 3)
        pygame.draw.circle(surface, (230, 230, 255), (cx + ex + 4, eye_y + 1), 2)
    
    # === NOSE ===
    nose_y = head_cy + 8
    pygame.draw.arc(surface, colors['skin_shadow'],
                   pygame.Rect(cx - 5, nose_y - 3, 10, 8), 3.5, 6.0, 2)
    
    # === BLUSH ===
    blush_surface = pygame.Surface((20, 12), pygame.SRCALPHA)
    pygame.draw.ellipse(blush_surface, (*colors['blush'], 80), (0, 0, 20, 12))
    surface.blit(blush_surface, (cx - 35, head_cy + 5))
    surface.blit(blush_surface, (cx + 15, head_cy + 5))
    
    # === MOUTH ===
    md = MOUTH_DEFS[mouth_shape]
    mouth_cx = cx
    mouth_cy = head_cy + 22
    
    if md['open']:
        # Outer mouth shape
        outer_rect = pygame.Rect(mouth_cx - md['w']//2, mouth_cy - md['h']//2,
                                md['w'], md['h'])
        pygame.draw.ellipse(surface, (160, 50, 50), outer_rect)
        # Inner mouth (darker)
        inner = outer_rect.inflate(-4, -4)
        if inner.width > 0 and inner.height > 0:
            pygame.draw.ellipse(surface, (90, 20, 20), inner)
        # Teeth hint for wide open mouths
        if mouth_shape in ['C', 'D']:
            teeth_rect = pygame.Rect(mouth_cx - md['w']//3, mouth_cy - md['h']//2,
                                    md['w']*2//3, md['h']//3)
            pygame.draw.ellipse(surface, (240, 240, 240), teeth_rect)
        # Tongue hint for D shape
        if mouth_shape == 'D':
            tongue_rect = pygame.Rect(mouth_cx - 6, mouth_cy + 2, 12, 8)
            pygame.draw.ellipse(surface, (200, 80, 80), tongue_rect)
    else:
        # Closed mouth - gentle smile
        pygame.draw.arc(surface, (140, 60, 60),
                       pygame.Rect(mouth_cx - md['w']//2, mouth_cy - 5,
                                  md['w'], 12),
                       3.3, 6.1, 2)
    
    # === EARS ===
    ear_y = head_cy - 2
    for side in [-1, 1]:
        ear_x = cx + side * 48
        pygame.draw.ellipse(surface, colors['skin'],
                           pygame.Rect(ear_x - 8, ear_y - 10, 16, 22))
        pygame.draw.ellipse(surface, colors['skin_shadow'],
                           pygame.Rect(ear_x - 5, ear_y - 6, 10, 14))


def main():
    os.makedirs('sprites/char1', exist_ok=True)
    os.makedirs('sprites/char2', exist_ok=True)
    
    for char_name, colors in CHARACTERS.items():
        for shape in MOUTH_SHAPES:
            surface = pygame.Surface((SPRITE_W, SPRITE_H), pygame.SRCALPHA)
            draw_character(surface, colors, shape)
            path = f'sprites/{char_name}/mouth_{shape}.png'
            pygame.image.save(surface, path)
            print(f"  Created {path}", flush=True)
    
    print("\nUpgraded sprites generated!", flush=True)


if __name__ == '__main__':
    main()
    pygame.quit()
