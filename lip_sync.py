"""
Lip Sync Engine - Uses Rhubarb Lip Sync to extract mouth shapes from audio.
Falls back to simple volume-based lip sync if Rhubarb isn't available.
"""
import os
import json
import subprocess
import wave
import struct
import math
from pathlib import Path


class RhubarbLipSync:
    """Use Rhubarb Lip Sync CLI for accurate phoneme-based mouth shapes."""
    
    def __init__(self, rhubarb_path='rhubarb/rhubarb.exe'):
        self.rhubarb_path = rhubarb_path
    
    def analyze(self, wav_path, dialogue_text=None):
        """
        Analyze audio file and return lip sync cues.
        Returns: list of {start: float, end: float, mouth: str}
        """
        cmd = [self.rhubarb_path, '-f', 'json', '--quiet']
        
        if dialogue_text:
            # Write dialogue to a temp file for Rhubarb's -d flag
            import tempfile
            dialog_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
            dialog_file.write(dialogue_text)
            dialog_file.close()
            cmd.extend(['-d', dialog_file.name])
        
        cmd.append(wav_path)
        
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=60)
            
            # Rhubarb outputs JSON to stdout even with non-zero exit codes
            # Try parsing stdout first
            stdout = result.stdout.decode('utf-8', errors='replace').strip()
            if not stdout:
                print(f"Rhubarb produced no output")
                return self._fallback_analyze(wav_path)
            
            data = json.loads(stdout)
            cues = []
            mouth_entries = data.get('mouthCues', [])
            
            for i, entry in enumerate(mouth_entries):
                end_time = mouth_entries[i + 1]['start'] if i + 1 < len(mouth_entries) else entry['end']
                mouth = entry['value']
                # Map X (silence) and G/H (extended shapes) to basic A-F
                if mouth == 'X':
                    mouth = 'A'  # Closed
                elif mouth == 'G':
                    mouth = 'C'
                elif mouth == 'H':
                    mouth = 'B'
                cues.append({
                    'start': entry['start'],
                    'end': end_time,
                    'mouth': mouth
                })
            
            return cues
            
        except FileNotFoundError:
            print(f"Rhubarb not found at {self.rhubarb_path}")
            return self._fallback_analyze(wav_path)
        except Exception as e:
            print(f"Rhubarb error: {e}")
            return self._fallback_analyze(wav_path)
    
    def _fallback_analyze(self, wav_path):
        """Simple volume-based fallback."""
        return SimpleLipSync().analyze(wav_path)


class SimpleLipSync:
    """
    Simple volume-based lip sync - no external tools needed.
    Maps audio amplitude to mouth shapes. Less accurate but works everywhere.
    """
    
    def analyze(self, wav_path, dialogue_text=None):
        """Analyze audio volume to approximate mouth shapes."""
        try:
            with wave.open(wav_path, 'r') as w:
                n_frames = w.getnframes()
                framerate = w.getframerate()
                n_channels = w.getnchannels()
                sampwidth = w.getsampwidth()
                raw = w.readframes(n_frames)
        except Exception as e:
            print(f"Error reading WAV: {e}")
            return [{'start': 0, 'end': 1, 'mouth': 'A'}]
        
        # Parse samples
        if sampwidth == 2:
            fmt = f'<{n_frames * n_channels}h'
            samples = struct.unpack(fmt, raw)
        else:
            # 1-byte samples
            samples = [s - 128 for s in raw]
        
        # If stereo, take just one channel
        if n_channels == 2:
            samples = samples[::2]
        
        # Analyze in chunks (every 50ms)
        chunk_size = int(framerate * 0.05)
        cues = []
        
        for i in range(0, len(samples), chunk_size):
            chunk = samples[i:i + chunk_size]
            if not chunk:
                break
            
            # RMS amplitude
            rms = math.sqrt(sum(s * s for s in chunk) / len(chunk))
            
            # Normalize (16-bit audio max is 32767)
            normalized = min(rms / 8000.0, 1.0)
            
            # Map to mouth shape
            if normalized < 0.02:
                mouth = 'A'  # Silence - closed
            elif normalized < 0.08:
                mouth = 'B'  # Quiet - slightly open
            elif normalized < 0.2:
                mouth = 'C'  # Medium - open
            elif normalized < 0.4:
                mouth = 'D'  # Loud - wide open
            elif normalized < 0.6:
                mouth = 'E'  # Very loud - rounded
            else:
                mouth = 'F'  # Peak - puckered
            
            start_time = i / framerate
            end_time = min((i + chunk_size) / framerate, n_frames / framerate)
            
            cues.append({
                'start': start_time,
                'end': end_time,
                'mouth': mouth
            })
        
        return cues


def get_lip_sync_engine():
    """Get the best available lip sync engine."""
    rhubarb_paths = [
        'rhubarb/Rhubarb-Lip-Sync-1.13.0-Windows/rhubarb.exe',
        'rhubarb/rhubarb.exe',
        'C:/rhubarb/rhubarb.exe',
    ]
    for path in rhubarb_paths:
        if os.path.exists(path):
            print(f"Using Rhubarb Lip Sync from {path}")
            return RhubarbLipSync(path)
    
    print("Rhubarb not found, using simple volume-based lip sync")
    print("For better results, download: https://github.com/DanielSWolf/rhubarb-lip-sync/releases")
    return SimpleLipSync()
