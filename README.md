# Puppet Stream 🎭

AI-powered animated puppet show that live streams two characters having a conversation.

## Architecture

```
Text dialogue (AI-generated or manual)
  → Piper TTS (local, free, two voices)
  → Rhubarb Lip Sync (phoneme/viseme extraction)
  → Pygame renderer (two characters with mouth animations)
  → OBS Window Capture → Stream
```

## Components

- **dialogue_engine.py** - Generates or loads dialogue between two characters
- **tts_engine.py** - Converts text to speech using Piper (local, free)
- **lip_sync.py** - Extracts mouth shapes from audio using Rhubarb
- **puppet_renderer.py** - Pygame window rendering two animated characters
- **main.py** - Orchestrates everything

## Dependencies

- Python 3.12
- Pygame
- Piper TTS (local)
- Rhubarb Lip Sync (CLI tool)
- OBS Studio (for streaming)

## Mouth Shapes (Preston Blair phoneme set)

- A: Closed mouth (silence, M, B, P)
- B: Slightly open (K, S, T, etc.)
- C: Open (E, AE)
- D: Wide open (A, I)
- E: Rounded slightly (O)
- F: Puckered (U, OO, W)

## Setup

```bash
pip install -r requirements.txt
python main.py
```
