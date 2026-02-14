"""Test piping JPEG frames to ffmpeg."""
import subprocess, io, os, time
from PIL import Image

# Find ffmpeg
paths = subprocess.run(['powershell', '-Command',
    '[System.Environment]::GetEnvironmentVariable("Path","Machine")+";"+[System.Environment]::GetEnvironmentVariable("Path","User")'],
    capture_output=True, text=True).stdout.strip()
FFMPEG = 'ffmpeg'
for p in paths.split(';'):
    ff = os.path.join(p.strip(), 'ffmpeg.exe')
    if os.path.exists(ff):
        FFMPEG = ff
        break

print(f"ffmpeg: {FFMPEG}")

# Test 1: image2pipe JPEG → MP4
cmd = [FFMPEG, '-y', '-f', 'image2pipe', '-framerate', '24', '-i', 'pipe:0',
       '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-t', '1', 'test_out.mp4']
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

for i in range(24):
    img = Image.new('RGB', (1280, 720), (i*10, 50, 50))
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=80)
    data = buf.getvalue()
    proc.stdin.write(data)
    proc.stdin.flush()
    print(f"  Wrote frame {i} ({len(data)} bytes)", flush=True)

proc.stdin.close()
out, err = proc.communicate(timeout=15)
print(f"Return: {proc.returncode}")
print(f"Stderr (last 500): {err.decode(errors='replace')[-500:]}")
print(f"Output: {os.path.exists('test_out.mp4')}")
if os.path.exists('test_out.mp4'):
    print(f"Size: {os.path.getsize('test_out.mp4')} bytes")

# Test 2: rawvideo → MP4 (for comparison)
print("\n--- Test rawvideo ---")
cmd2 = [FFMPEG, '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24',
        '-video_size', '1280x720', '-framerate', '24', '-i', 'pipe:0',
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-t', '1', 'test_out2.mp4']
proc2 = subprocess.Popen(cmd2, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

for i in range(24):
    img = Image.new('RGB', (1280, 720), (i*10, 50, 50))
    proc2.stdin.write(img.tobytes())
    proc2.stdin.flush()
    print(f"  Wrote frame {i} ({len(img.tobytes())} bytes)", flush=True)

proc2.stdin.close()
out2, err2 = proc2.communicate(timeout=15)
print(f"Return: {proc2.returncode}")
print(f"Stderr (last 500): {err2.decode(errors='replace')[-500:]}")
print(f"Output: {os.path.exists('test_out2.mp4')}")
if os.path.exists('test_out2.mp4'):
    print(f"Size: {os.path.getsize('test_out2.mp4')} bytes")
