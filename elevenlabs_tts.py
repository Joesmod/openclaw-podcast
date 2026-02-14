"""ElevenLabs TTS engine for the podcast system.
Drop-in replacement for Windows SAPI TTS.
"""
import os, wave, struct, io

ELEVENLABS_API_KEY = 'sk_b5581185d09b7bb5a666d0279a028aadfae33713c8306f3b'

# Voice assignments
VOICES = {
    'kah': 'IKne3meq5aSn9XLyUdCD',    # Charlie - Deep, Confident, Energetic
    'scopey': 'CwhRBWXzGAHq8TQ4Fs17',  # Roger - Laid-Back, Casual
    'jim': 'TX3LPaxmHKxFdv7VOQHJ',     # Liam - Energetic, Social Media Creator
    'raj': 'cjVigY5qzO86Huf0OWal',     # Eric - Smooth, Trustworthy
}

# Map character number (1,2) to name for a given pair
def _char_num_to_name(char_num, c1_name, c2_name):
    return c1_name if char_num == 1 else c2_name

_client = None
def _get_client():
    global _client
    if _client is None:
        from elevenlabs import ElevenLabs
        _client = ElevenLabs(api_key=ELEVENLABS_API_KEY)
    return _client

_counter = [0]
def synth_tts_elevenlabs(text, char_num, c1_name='kah', c2_name='scopey'):
    """Generate TTS with ElevenLabs. Returns path to WAV file."""
    char_name = _char_num_to_name(char_num, c1_name, c2_name)
    voice_id = VOICES.get(char_name, VOICES['scopey'])
    
    client = _get_client()
    _counter[0] += 1
    out_dir = os.path.join(os.path.dirname(__file__), 'tts_cache')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f'el_{_counter[0]:04d}.wav')
    
    try:
        # Generate audio
        audio_gen = client.text_to_speech.convert(
            voice_id=voice_id,
            text=text,
            model_id="eleven_turbo_v2_5",
            output_format="pcm_22050",
        )
        
        # Collect PCM bytes
        pcm_data = b''
        for chunk in audio_gen:
            pcm_data += chunk
        
        # Write as WAV (PCM 16-bit, 22050 Hz, mono)
        with wave.open(out_path, 'w') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)
            wf.writeframes(pcm_data)
        
        return out_path
    except Exception as e:
        print(f"  ElevenLabs error: {e}", flush=True)
        return None


if __name__ == '__main__':
    # Test
    for name in ['kah', 'scopey', 'jim', 'raj']:
        char_num = 1 if name in ['kah', 'jim'] else 2
        path = synth_tts_elevenlabs(f"Testing voice for {name}. This is a test.", char_num, name, 'scopey')
        if path:
            with wave.open(path) as w:
                dur = w.getnframes() / w.getframerate()
            print(f"{name}: {dur:.1f}s - {path}")
        else:
            print(f"{name}: FAILED")
