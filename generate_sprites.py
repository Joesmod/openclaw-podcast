"""
Generate simple character sprites with different mouth shapes.
Creates two characters (blue and red) with 6 mouth positions each (A-F).
These are placeholder sprites - replace with real art later!
"""
import os

try:
    import pygame
except ImportError:
    print("Pygame not installed yet. Run: pip install pygame")
    exit(1)

pygame.init()

SPRITE_SIZE = (200, 300)
MOUTH_SHAPES = ['A', 'B', 'C', 'D', 'E', 'F']

# Character colors
CHARACTERS = {
    'char1': {
        'body': (70, 130, 230),      # Blue
        'skin': (255, 220, 185),
        'eye': (40, 40, 40),
        'name': 'Blue'
    },
    'char2': {
        'body': (230, 70, 70),        # Red
        'skin': (240, 200, 170),
        'eye': (40, 40, 40),
        'name': 'Red'
    }
}

# Mouth shape definitions (x_offset, y_offset, width, height, is_open)
MOUTH_DEFS = {
    'A': {'w': 20, 'h': 3, 'open': False},    # Closed
    'B': {'w': 22, 'h': 8, 'open': True},      # Slightly open
    'C': {'w': 28, 'h': 14, 'open': True},     # Open
    'D': {'w': 30, 'h': 20, 'open': True},     # Wide open
    'E': {'w': 18, 'h': 14, 'open': True},     # Rounded slightly
    'F': {'w': 14, 'h': 12, 'open': True},     # Puckered
}


def draw_character(surface, colors, mouth_shape):
    """Draw a simple cartoon character with the given mouth shape."""
    w, h = SPRITE_SIZE
    surface.fill((0, 0, 0, 0))  # Transparent background

    cx = w // 2
    
    # Body (rectangle with rounded feel)
    body_rect = pygame.Rect(cx - 50, 160, 100, 130)
    pygame.draw.rect(surface, colors['body'], body_rect, border_radius=15)
    
    # Head (circle)
    head_center = (cx, 110)
    pygame.draw.circle(surface, colors['skin'], head_center, 55)
    
    # Eyes
    pygame.draw.circle(surface, (255, 255, 255), (cx - 18, 100), 12)
    pygame.draw.circle(surface, (255, 255, 255), (cx + 18, 100), 12)
    pygame.draw.circle(surface, colors['eye'], (cx - 18, 100), 6)
    pygame.draw.circle(surface, colors['eye'], (cx + 18, 100), 6)
    # Eye highlights
    pygame.draw.circle(surface, (255, 255, 255), (cx - 16, 98), 3)
    pygame.draw.circle(surface, (255, 255, 255), (cx + 20, 98), 3)
    
    # Mouth
    md = MOUTH_DEFS[mouth_shape]
    mouth_x = cx - md['w'] // 2
    mouth_y = 130 - md['h'] // 2
    
    if md['open']:
        # Open mouth - ellipse
        mouth_rect = pygame.Rect(mouth_x, mouth_y, md['w'], md['h'])
        pygame.draw.ellipse(surface, (180, 50, 50), mouth_rect)
        # Inner mouth (darker)
        inner = mouth_rect.inflate(-4, -4)
        if inner.width > 0 and inner.height > 0:
            pygame.draw.ellipse(surface, (100, 20, 20), inner)
    else:
        # Closed mouth - line
        pygame.draw.line(surface, (150, 60, 60), 
                        (mouth_x, 130), (mouth_x + md['w'], 130), 3)


def main():
    os.makedirs('sprites/char1', exist_ok=True)
    os.makedirs('sprites/char2', exist_ok=True)
    
    for char_name, colors in CHARACTERS.items():
        for shape in MOUTH_SHAPES:
            surface = pygame.Surface(SPRITE_SIZE, pygame.SRCALPHA)
            draw_character(surface, colors, shape)
            path = f'sprites/{char_name}/mouth_{shape}.png'
            pygame.image.save(surface, path)
            print(f"  Created {path}")
    
    print("\nAll sprites generated! Replace with real art whenever you want.")
    print("Each character needs: mouth_A.png through mouth_F.png")


if __name__ == '__main__':
    main()
    pygame.quit()
