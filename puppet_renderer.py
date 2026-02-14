"""
Puppet Renderer - Pygame window that displays two animated characters.
OBS captures this window for streaming.
"""
import os
import time
import json
import pygame
import threading
from pathlib import Path


class Character:
    def __init__(self, name, sprite_dir, position, facing='right'):
        self.name = name
        self.position = position  # (x, y) center position
        self.facing = facing
        self.current_mouth = 'A'  # Closed by default
        self.is_talking = False
        self.sprites = {}
        self.bob_offset = 0
        self.bob_speed = 2.0
        self.bob_amplitude = 3
        
        # Load mouth sprites
        for shape in ['A', 'B', 'C', 'D', 'E', 'F']:
            path = os.path.join(sprite_dir, f'mouth_{shape}.png')
            if os.path.exists(path):
                sprite = pygame.image.load(path).convert_alpha()
                if facing == 'left':
                    sprite = pygame.transform.flip(sprite, True, False)
                self.sprites[shape] = sprite
            else:
                print(f"Warning: Missing sprite {path}")
    
    def set_mouth(self, shape):
        if shape in self.sprites:
            self.current_mouth = shape
    
    def update(self, dt):
        # Gentle bobbing when talking
        if self.is_talking:
            self.bob_offset = self.bob_amplitude * \
                abs(pygame.math.Vector2(0, 1).rotate(time.time() * self.bob_speed * 360).y)
        else:
            self.bob_offset *= 0.9  # Settle back down
    
    def draw(self, surface):
        sprite = self.sprites.get(self.current_mouth, self.sprites.get('A'))
        if sprite:
            rect = sprite.get_rect()
            rect.centerx = self.position[0]
            rect.bottom = self.position[1] - int(self.bob_offset)
            surface.blit(sprite, rect)


class SubtitleBar:
    def __init__(self, font, screen_width, y_position):
        self.font = font
        self.screen_width = screen_width
        self.y = y_position
        self.text = ""
        self.speaker = ""
        self.alpha = 0
        self.target_alpha = 0
        
    def set_text(self, speaker, text):
        self.speaker = speaker
        self.text = text
        self.target_alpha = 255
    
    def clear(self):
        self.target_alpha = 0
        
    def update(self, dt):
        # Fade in/out
        if self.alpha < self.target_alpha:
            self.alpha = min(self.alpha + 600 * dt, 255)
        elif self.alpha > self.target_alpha:
            self.alpha = max(self.alpha - 400 * dt, 0)
            if self.alpha <= 0:
                self.text = ""
                self.speaker = ""
    
    def draw(self, surface):
        if self.alpha <= 0 or not self.text:
            return
            
        # Background bar
        bar_height = 60
        bar_surface = pygame.Surface((self.screen_width, bar_height), pygame.SRCALPHA)
        bar_surface.fill((0, 0, 0, int(self.alpha * 0.7)))
        surface.blit(bar_surface, (0, self.y))
        
        # Speaker name
        if self.speaker:
            name_surf = self.font.render(f"{self.speaker}: ", True, (255, 220, 100))
            name_surf.set_alpha(int(self.alpha))
            surface.blit(name_surf, (20, self.y + 8))
            text_x = 20 + name_surf.get_width()
        else:
            text_x = 20
        
        # Dialogue text
        text_surf = self.font.render(self.text, True, (255, 255, 255))
        text_surf.set_alpha(int(self.alpha))
        surface.blit(text_surf, (text_x, self.y + 8))


class PuppetStage:
    """Main stage that renders two characters and subtitles."""
    
    def __init__(self, width=1280, height=720, title="Puppet Stream 🎭"):
        pygame.init()
        pygame.display.set_caption(title)
        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()
        self.width = width
        self.height = height
        self.running = True
        
        # Background color (nice gradient would be better but solid for now)
        self.bg_color = (30, 30, 50)
        
        # Font for subtitles
        self.font = pygame.font.SysFont('segoeui', 24, bold=True)
        self.title_font = pygame.font.SysFont('segoeui', 18)
        
        # Characters
        self.char1 = Character(
            "Blue", "sprites/char1",
            position=(width // 4, height - 120),
            facing='right'
        )
        self.char2 = Character(
            "Red", "sprites/char2",
            position=(3 * width // 4, height - 120),
            facing='left'
        )
        
        # Subtitles
        self.subtitles = SubtitleBar(self.font, width, height - 80)
        
        # Lip sync timeline (loaded from rhubarb output)
        self.active_lipsync = None  # {character, cues: [{start, end, mouth}], start_time}
        
        # Command queue for thread-safe updates
        self.command_queue = []
        self.lock = threading.Lock()
        
    def queue_command(self, cmd):
        """Thread-safe command queue."""
        with self.lock:
            self.command_queue.append(cmd)
    
    def process_commands(self):
        with self.lock:
            commands = self.command_queue[:]
            self.command_queue.clear()
        
        for cmd in commands:
            if cmd['type'] == 'speak':
                char = self.char1 if cmd['character'] == 1 else self.char2
                char.is_talking = True
                self.subtitles.set_text(char.name, cmd['text'])
                if 'cues' in cmd:
                    self.active_lipsync = {
                        'character': char,
                        'cues': cmd['cues'],
                        'start_time': time.time()
                    }
            elif cmd['type'] == 'stop_speak':
                char = self.char1 if cmd['character'] == 1 else self.char2
                char.is_talking = False
                char.set_mouth('A')
                self.subtitles.clear()
                self.active_lipsync = None
    
    def update_lipsync(self):
        """Update mouth shapes based on active lip sync timeline."""
        if not self.active_lipsync:
            return
            
        elapsed = time.time() - self.active_lipsync['start_time']
        char = self.active_lipsync['character']
        cues = self.active_lipsync['cues']
        
        # Find current cue
        current_mouth = 'A'
        for cue in cues:
            if cue['start'] <= elapsed <= cue['end']:
                current_mouth = cue['mouth']
                break
            elif elapsed < cue['start']:
                break
        
        char.set_mouth(current_mouth)
    
    def draw_background(self):
        """Draw the stage background."""
        self.screen.fill(self.bg_color)
        
        # Simple stage floor
        floor_rect = pygame.Rect(0, self.height - 100, self.width, 100)
        pygame.draw.rect(self.screen, (50, 50, 70), floor_rect)
        pygame.draw.line(self.screen, (80, 80, 100), 
                        (0, self.height - 100), (self.width, self.height - 100), 2)
        
        # Title
        title = self.title_font.render("🎭 Puppet Stream", True, (120, 120, 150))
        self.screen.blit(title, (10, 10))
    
    def run(self):
        """Main render loop."""
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    # Debug: test mouth shapes with number keys
                    elif event.key == pygame.K_1:
                        self.char1.is_talking = not self.char1.is_talking
                    elif event.key == pygame.K_2:
                        self.char2.is_talking = not self.char2.is_talking
            
            # Process thread-safe commands
            self.process_commands()
            
            # Update lip sync
            self.update_lipsync()
            
            # Update characters
            self.char1.update(dt)
            self.char2.update(dt)
            self.subtitles.update(dt)
            
            # Draw
            self.draw_background()
            self.char1.draw(self.screen)
            self.char2.draw(self.screen)
            self.subtitles.draw(self.screen)
            
            pygame.display.flip()
        
        pygame.quit()


if __name__ == '__main__':
    # Quick test - just shows the stage with two characters
    stage = PuppetStage()
    
    # Demo: cycle mouth shapes
    import threading
    def demo_talk():
        time.sleep(2)
        shapes = ['A', 'B', 'C', 'D', 'E', 'F']
        for i in range(3):
            for shape in shapes:
                stage.char1.set_mouth(shape)
                stage.char1.is_talking = True
                stage.subtitles.set_text("Blue", f"Testing mouth shape: {shape}")
                time.sleep(0.3)
            stage.char1.is_talking = False
            stage.char1.set_mouth('A')
            time.sleep(0.5)
            for shape in shapes:
                stage.char2.set_mouth(shape)
                stage.char2.is_talking = True
                stage.subtitles.set_text("Red", f"Testing mouth shape: {shape}")
                time.sleep(0.3)
            stage.char2.is_talking = False
            stage.char2.set_mouth('A')
            time.sleep(0.5)
    
    t = threading.Thread(target=demo_talk, daemon=True)
    t.start()
    stage.run()
