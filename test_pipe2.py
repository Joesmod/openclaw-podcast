"""Test piping JPEG frames to ffmpeg with audio, output to file."""
import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import subprocess, io, os, time, wave, threading
from PIL import Image

paths = subprocess.run(['powershell', '-Command',
    '[System.Environment]::GetEnvironmentVariable("Path","Machine")+";"+[System.Environment]::GetEnvironmentVariable("Path","User")'],
    capture_output=True, text=True).stdout.strip()
FFMPEG = 'ffmpeg'
for p in paths.split(';'):
    ff = os.path.join(p.strip(), 'ffmpeg.exe')
    if os.path.exists(ff):
        FFMPEG = ff
        break

# Generate a 5-second silent WAV
wav_path = 'test_audio.wav'
with wave.open(wav_path, 'w') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(22050)
    w.writeframes(b'\x00' * (22050 * 2 * 5))

FPS = 24
total_frames = FPS * 5  # 5 seconds

# Test 1: Output to file
print("=== Test: image2pipe + WAV → file ===")
cmd = [FFMPEG, '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-i', 'pipe:0',
       '-i', wav_path,
       '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p',
       '-c:a', 'aac', '-b:a', '128k', '-shortest',
       'test_piped.mp4']
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                        bufsize=10*1024*1024)
def drain(p):
    while True:
        line = p.stderr.readline()
        if not line: break
threading.Thread(target=drain, args=(proc,), daemon=True).start()

t0 = time.time()
for i in range(total_frames):
    img = Image.new('RGB', (1280, 720), (i*2 % 255, 50, 100))
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=80)
    proc.stdin.write(buf.getvalue())
    if i % 24 == 0:
        print(f"  Frame {i}/{total_frames} ({time.time()-t0:.1f}s)", flush=True)

proc.stdin.close()
proc.wait(timeout=30)
elapsed = time.time() - t0
print(f"Done: {elapsed:.2f}s for {total_frames} frames")
print(f"Output: {os.path.getsize('test_piped.mp4')} bytes")

# Test 2: Output to RTMP
print("\n=== Test: image2pipe + WAV → RTMP ===")
rtmp = "rtmp://x.rtmp.youtube.com/live2/km3q-q6xh-64mg-d4b2-b3tr"
cmd2 = [FFMPEG, '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-i', 'pipe:0',
       '-i', wav_path,
       '-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'zerolatency',
       '-b:v', '2500k', '-pix_fmt', 'yuv420p',
       '-c:a', 'aac', '-b:a', '128k', '-g', str(FPS*2),
       '-shortest', '-f', 'flv', rtmp]
proc2 = subprocess.Popen(cmd2, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                         bufsize=10*1024*1024)
threading.Thread(target=drain, args=(proc2,), daemon=True).start()

t0 = time.time()
for i in range(total_frames):
    img = Image.new('RGB', (1280, 720), (i*2 % 255, 80, 50))
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=80)
    proc2.stdin.write(buf.getvalue())
    if i % 24 == 0:
        print(f"  Frame {i}/{total_frames} ({time.time()-t0:.1f}s)", flush=True)

proc2.stdin.close()
print("  Waiting for ffmpeg to finish...", flush=True)
proc2.wait(timeout=30)
elapsed = time.time() - t0
print(f"Done: {elapsed:.2f}s for {total_frames} frames, return={proc2.returncode}")

# Cleanup
os.remove(wav_path)
os.remove('test_piped.mp4')
