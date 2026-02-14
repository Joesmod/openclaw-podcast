"""
YouTube Live Chat Monitor - reads chat messages and writes them to a file
that can be picked up by other processes.
"""
import pytchat
import json
import time
import sys
import os

VIDEO_ID = sys.argv[1] if len(sys.argv) > 1 else "WwwbF4wBXn8"
CHAT_LOG = "chat_messages.jsonl"
LATEST_FILE = "chat_latest.json"  # Most recent messages for pickup

print(f"Connecting to YouTube live chat for video: {VIDEO_ID}", flush=True)

try:
    chat = pytchat.create(video_id=VIDEO_ID)
    print("Connected! Monitoring chat...", flush=True)
except Exception as e:
    print(f"Error connecting: {e}", flush=True)
    sys.exit(1)

seen = set()
batch = []

while chat.is_alive():
    try:
        for c in chat.get().sync_items():
            msg = {
                "author": c.author.name,
                "message": c.message,
                "timestamp": c.datetime,
                "id": c.id,
            }
            if c.id not in seen:
                seen.add(c.id)
                batch.append(msg)
                print(f"[CHAT] {c.author.name}: {c.message}", flush=True)
                
                # Append to log
                with open(CHAT_LOG, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(msg, ensure_ascii=False) + '\n')
        
        # Write latest batch for pickup
        if batch:
            with open(LATEST_FILE, 'w', encoding='utf-8') as f:
                json.dump(batch[-20:], f, ensure_ascii=False)  # Keep last 20
        
        time.sleep(5)
    except Exception as e:
        print(f"Error: {e}", flush=True)
        time.sleep(10)

print("Chat ended.", flush=True)
