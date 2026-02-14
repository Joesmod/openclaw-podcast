"""
Puppet Stream - Main orchestrator.
Runs two animated characters having a conversation, ready for OBS capture.

Usage:
  python main.py                    # Run with sample dialogue
  python main.py --dialogue file    # Load dialogue from JSON file
"""
import os
import sys
import time
import json
import threading
import argparse
from pathlib import Path

# Fix Windows console encoding for emoji
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Ensure we're in the right directory
os.chdir(Path(__file__).parent)

import pygame
from puppet_renderer import PuppetStage
from tts_engine import get_tts_engine
from lip_sync import get_lip_sync_engine


# Sample dialogue for testing
SAMPLE_DIALOGUE = [
    {"character": 1, "text": "Hey there! Welcome to the puppet show!"},
    {"character": 2, "text": "Thanks! It's great to be here. What are we talking about today?"},
    {"character": 1, "text": "We're going to discuss the meaning of life, the universe, and everything."},
    {"character": 2, "text": "Oh wow, that's quite the topic. I think the answer is forty two."},
    {"character": 1, "text": "That's what they say! But what's the actual question?"},
    {"character": 2, "text": "Nobody knows. That's the whole point, isn't it?"},
    {"character": 1, "text": "Fair enough. Well, thanks for watching everyone!"},
    {"character": 2, "text": "See you next time! Don't forget to like and subscribe!"},
]


class PuppetShow:
    """Orchestrates TTS, lip sync, and rendering for a puppet conversation."""
    
    def __init__(self, dialogue=None):
        self.dialogue = dialogue or SAMPLE_DIALOGUE
        self.tts = get_tts_engine()
        self.lip_sync = get_lip_sync_engine()
        self.stage = None
        self.is_playing = False
        
    def preprocess_dialogue(self):
        """Generate all audio and lip sync data before starting."""
        print("\n🎙️  Generating speech audio...")
        for i, line in enumerate(self.dialogue):
            print(f"  [{i+1}/{len(self.dialogue)}] Character {line['character']}: {line['text'][:50]}...")
            
            # Generate audio
            audio_path = self.tts.synthesize(line['text'], line['character'])
            if audio_path:
                line['audio_path'] = audio_path
                line['duration'] = self.tts.get_audio_duration(audio_path)
                
                # Generate lip sync cues
                print(f"    Analyzing lip sync...")
                line['cues'] = self.lip_sync.analyze(audio_path, line['text'])
                print(f"    ✓ {line['duration']:.1f}s, {len(line['cues'])} mouth cues")
            else:
                print(f"    ⚠ Failed to generate audio, using fallback timing")
                line['audio_path'] = None
                line['duration'] = len(line['text']) * 0.06  # ~60ms per character
                line['cues'] = []
        
        print("✅ All audio preprocessed!\n")
    
    def play_dialogue(self):
        """Play through the dialogue sequence."""
        time.sleep(2)  # Wait for window to be ready
        
        pygame.mixer.init()
        
        for i, line in enumerate(self.dialogue):
            if not self.stage.running:
                break
            
            char_id = line['character']
            
            # Start speaking
            self.stage.queue_command({
                'type': 'speak',
                'character': char_id,
                'text': line['text'],
                'cues': line.get('cues', [])
            })
            
            # Play audio
            if line.get('audio_path') and os.path.exists(line['audio_path']):
                try:
                    pygame.mixer.music.load(line['audio_path'])
                    pygame.mixer.music.play()
                    
                    # Wait for audio to finish
                    while pygame.mixer.music.get_busy() and self.stage.running:
                        time.sleep(0.05)
                except Exception as e:
                    print(f"Audio playback error: {e}")
                    time.sleep(line.get('duration', 2))
            else:
                # No audio - just wait based on text length
                time.sleep(line.get('duration', 2))
            
            # Stop speaking
            self.stage.queue_command({
                'type': 'stop_speak',
                'character': char_id
            })
            
            # Pause between lines
            time.sleep(0.8)
        
        # Show end message
        time.sleep(1)
        print("\n🎬 Dialogue complete!")
        
        # Loop if still running
        if self.stage.running:
            print("Looping dialogue... (press Escape to quit)")
            time.sleep(2)
            self.play_dialogue()
    
    def run(self):
        """Main entry point."""
        print("🎭 Puppet Stream")
        print("=" * 40)
        
        # Check for sprites
        if not os.path.exists('sprites/char1/mouth_A.png'):
            print("\n📦 Generating character sprites...")
            import generate_sprites
            generate_sprites.main()
        
        # Preprocess all dialogue
        self.preprocess_dialogue()
        
        # Create the stage
        print("🎬 Opening stage window...")
        print("   Point OBS Window Capture at 'Puppet Stream 🎭'")
        print("   Press Escape to quit\n")
        
        self.stage = PuppetStage()
        
        # Start dialogue playback in background thread
        dialogue_thread = threading.Thread(target=self.play_dialogue, daemon=True)
        dialogue_thread.start()
        
        # Run the renderer (blocks until window closed)
        self.stage.run()


def main():
    parser = argparse.ArgumentParser(description='Puppet Stream - Animated puppet conversation')
    parser.add_argument('--dialogue', type=str, help='Path to dialogue JSON file')
    args = parser.parse_args()
    
    dialogue = None
    if args.dialogue:
        with open(args.dialogue, 'r') as f:
            dialogue = json.load(f)
    
    show = PuppetShow(dialogue)
    show.run()


if __name__ == '__main__':
    main()
