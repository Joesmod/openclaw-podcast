"""
TTS Engine - Text to Speech using Piper (local, free, open source).
Generates audio files for each line of dialogue.
"""
import os
import subprocess
import json
import wave
from pathlib import Path


class PiperTTS:
    """Local TTS using Piper - fast, free, runs on CPU."""
    
    def __init__(self, piper_path='piper/piper.exe'):
        self.piper_path = piper_path
        self.output_dir = Path('audio_cache')
        self.output_dir.mkdir(exist_ok=True)
        
        # Voice models - two distinct voices for two characters
        # These will be downloaded on first run
        self.voices = {
            1: 'en_US-lessac-medium',     # Character 1 voice
            2: 'en_US-libritts_r-medium',  # Character 2 voice (different)
        }
    
    def synthesize(self, text, character_id, output_filename=None):
        """
        Convert text to speech audio file.
        Returns path to the generated WAV file.
        """
        if output_filename is None:
            # Generate a filename from the text hash
            import hashlib
            text_hash = hashlib.md5(text.encode()).hexdigest()[:10]
            output_filename = f"char{character_id}_{text_hash}.wav"
        
        output_path = self.output_dir / output_filename
        
        # Skip if already cached
        if output_path.exists():
            return str(output_path)
        
        voice = self.voices.get(character_id, self.voices[1])
        
        cmd = [
            self.piper_path,
            '--model', voice,
            '--output_file', str(output_path),
        ]
        
        try:
            proc = subprocess.run(
                cmd,
                input=text.encode('utf-8'),
                capture_output=True,
                timeout=30
            )
            if proc.returncode != 0:
                print(f"Piper TTS error: {proc.stderr.decode()}")
                return None
            return str(output_path)
        except FileNotFoundError:
            print(f"Piper not found at {self.piper_path}")
            print("Download from: https://github.com/rhasspy/piper/releases")
            return None
        except subprocess.TimeoutExpired:
            print("TTS timed out")
            return None
    
    def get_audio_duration(self, wav_path):
        """Get duration of a WAV file in seconds."""
        with wave.open(wav_path, 'r') as w:
            frames = w.getnframes()
            rate = w.getframerate()
            return frames / float(rate)


class SimpleTTS:
    """
    Fallback TTS using Windows SAPI (built-in, no install needed).
    Less realistic but works immediately.
    """
    
    def __init__(self):
        self.output_dir = Path('audio_cache')
        self.output_dir.mkdir(exist_ok=True)
    
    def synthesize(self, text, character_id, output_filename=None):
        """Use Windows built-in TTS as fallback."""
        if output_filename is None:
            import hashlib
            text_hash = hashlib.md5(text.encode()).hexdigest()[:10]
            output_filename = f"char{character_id}_{text_hash}.wav"
        
        output_path = self.output_dir / output_filename
        if output_path.exists():
            return str(output_path)
        
        # Use PowerShell to access Windows SAPI
        # Select different voices for different characters
        ps_script = f'''
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = $synth.GetInstalledVoices() | Where-Object {{ $_.Enabled }}
$voiceIdx = {character_id - 1} % $voices.Count
$synth.SelectVoice($voices[$voiceIdx].VoiceInfo.Name)
$synth.Rate = {'-1' if character_id == 2 else '0'}
$synth.SetOutputToWaveFile("{str(output_path).replace(chr(92), '/')}")
$synth.Speak("{text.replace('"', '`"')}")
$synth.Dispose()
'''
        try:
            result = subprocess.run(
                ['powershell', '-Command', ps_script],
                capture_output=True,
                timeout=30
            )
            if result.returncode == 0 and output_path.exists():
                return str(output_path)
            else:
                print(f"Windows TTS error: {result.stderr.decode()}")
                return None
        except Exception as e:
            print(f"TTS error: {e}")
            return None
    
    def get_audio_duration(self, wav_path):
        with wave.open(wav_path, 'r') as w:
            return w.getnframes() / float(w.getframerate())


def get_tts_engine():
    """Get the best available TTS engine."""
    # Try Piper first
    piper_paths = [
        'piper/piper.exe',
        'C:/piper/piper.exe',
    ]
    for path in piper_paths:
        if os.path.exists(path):
            print(f"Using Piper TTS from {path}")
            return PiperTTS(path)
    
    # Fall back to Windows SAPI
    print("Piper not found, using Windows built-in TTS (less realistic)")
    print("For better voices, download Piper: https://github.com/rhasspy/piper/releases")
    return SimpleTTS()
