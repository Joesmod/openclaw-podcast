"""
Generate mouth overlay sprites for each character.
Rhubarb outputs shapes A-H, X:
  A - Closed (MBP sounds)
  B - Slightly open (most consonants)
  C - Open (EE, AE)
  D - Wide open (AA, AH)
  E - Rounded (OH)
  F - Puckered (OO, W)
  G - Upper teeth on lower lip (F, V)
  H - L sound (tongue visible)
  X - Silence / closed rest
"""
import os
from PIL import Image, ImageDraw

# Mouth positions per character (on 1024x1536 original)
# Format: (center_x, center_y, width, height_scale)
MOUTH_POS = {
    'kah': (410, 530, 80, 1.0),    # Stern, clean-shaven
    'raj': (420, 550, 75, 1.0),     # Has stubble
    'jim': (420, 540, 80, 1.0),     # Clean face
    'scopey': (420, 590, 70, 0.9),  # Has beard/goatee
}

# Mouth shape colors - darker interior, lip-colored edges
def get_skin_tone(char_name):
    """Approximate skin tones from character art."""
    tones = {
        'kah': {'skin': (180, 140, 110), 'lip': (150, 100, 80), 'interior': (80, 30, 30)},
        'raj': {'skin': (160, 120, 90), 'lip': (140, 90, 70), 'interior': (70, 25, 25)},
        'jim': {'skin': (190, 155, 125), 'lip': (160, 110, 90), 'interior': (85, 35, 35)},
        'scopey': {'skin': (175, 140, 110), 'lip': (145, 95, 75), 'interior': (75, 30, 30)},
    }
    return tones.get(char_name, tones['kah'])

def draw_mouth_shape(char_name, shape, size=(120, 80)):
    """Draw a mouth shape overlay. Returns RGBA image."""
    w, h = size
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    tone = get_skin_tone(char_name)
    lip = tone['lip']
    interior = tone['interior']
    lip_a = lip + (220,)  # Semi-transparent lips
    interior_a = interior + (200,)
    
    cx, cy = w // 2, h // 2
    
    if shape == 'X' or shape == 'A':
        # Closed mouth - thin line
        draw.line([(cx - 25, cy), (cx + 25, cy)], fill=lip_a, width=3)
        
    elif shape == 'B':
        # Slightly open
        draw.ellipse([(cx-20, cy-6), (cx+20, cy+6)], fill=interior_a, outline=lip_a, width=2)
        
    elif shape == 'C':
        # Open (EE sound) - wider
        draw.ellipse([(cx-25, cy-10), (cx+25, cy+10)], fill=interior_a, outline=lip_a, width=2)
        # Teeth hint
        draw.rectangle([(cx-18, cy-8), (cx+18, cy-3)], fill=(230, 230, 230, 180))
        
    elif shape == 'D':
        # Wide open (AA) - tall oval
        draw.ellipse([(cx-22, cy-16), (cx+22, cy+16)], fill=interior_a, outline=lip_a, width=2)
        # Upper teeth
        draw.rectangle([(cx-16, cy-13), (cx+16, cy-6)], fill=(230, 230, 230, 180))
        
    elif shape == 'E':
        # Rounded (OH) - circle
        draw.ellipse([(cx-15, cy-15), (cx+15, cy+15)], fill=interior_a, outline=lip_a, width=2)
        
    elif shape == 'F':
        # Puckered (OO, W) - small circle
        draw.ellipse([(cx-10, cy-10), (cx+10, cy+10)], fill=interior_a, outline=lip_a, width=2)
        
    elif shape == 'G':
        # F/V sound - upper teeth on lower lip
        draw.ellipse([(cx-20, cy-5), (cx+20, cy+8)], fill=interior_a, outline=lip_a, width=2)
        # Teeth more visible
        draw.rectangle([(cx-16, cy-4), (cx+16, cy+1)], fill=(230, 230, 230, 200))
        
    elif shape == 'H':
        # L sound - slightly open with tongue hint
        draw.ellipse([(cx-18, cy-8), (cx+18, cy+8)], fill=interior_a, outline=lip_a, width=2)
        # Tongue hint
        draw.ellipse([(cx-6, cy+1), (cx+6, cy+7)], fill=(180, 90, 90, 160))
    
    return img


def generate_all_mouths():
    """Generate mouth sprites for all characters and shapes."""
    out_dir = 'mouth_sprites'
    os.makedirs(out_dir, exist_ok=True)
    
    shapes = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'X']
    
    for char_name in MOUTH_POS:
        char_dir = f'{out_dir}/{char_name}'
        os.makedirs(char_dir, exist_ok=True)
        
        for shape in shapes:
            img = draw_mouth_shape(char_name, shape)
            path = f'{char_dir}/{shape}.png'
            img.save(path)
            print(f"  {char_name}/{shape}.png", flush=True)
    
    print(f"\nGenerated {len(MOUTH_POS) * len(shapes)} mouth sprites in {out_dir}/")
    
    # Also save mouth position data
    import json
    with open(f'{out_dir}/positions.json', 'w') as f:
        json.dump(MOUTH_POS, f, indent=2)
    print(f"Saved positions to {out_dir}/positions.json")


if __name__ == '__main__':
    generate_all_mouths()
