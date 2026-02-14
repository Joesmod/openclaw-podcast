"""
Chat Command Queue — reads YouTube live chat via pytchat, parses commands,
and exposes a thread-safe queue for the render pipeline.

Commands:
  !topic <subject>   — suggest next episode topic
  !laugh             — characters react with laughter next episode
  !angry             — characters get heated
  !roast <name>      — roast a character or viewer
  !debate            — force a debate format
  !wholesome         — force a wholesome moment

The render loop checks get_pending_commands() between episodes.
"""
import pytchat
import json
import time
import threading
import os
from collections import deque

VIDEO_ID = "WwwbF4wBXn8"
CHAT_LOG = "chat_messages.jsonl"

# Thread-safe command queue
_command_queue = deque(maxlen=50)
_lock = threading.Lock()
_chat_thread = None
_running = False

VALID_COMMANDS = {
    '!topic', '!laugh', '!angry', '!roast', '!debate', '!wholesome',
    '!serious', '!random', '!hot-take'
}

def parse_command(message):
    """Parse a chat message into (command, arg) or None."""
    msg = message.strip()
    if not msg.startswith('!'):
        return None
    parts = msg.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ''
    if cmd in VALID_COMMANDS:
        return (cmd, arg)
    return None

def _monitor_loop():
    global _running
    print(f"[CHAT-CMD] Connecting to YouTube chat: {VIDEO_ID}", flush=True)
    try:
        chat = pytchat.create(video_id=VIDEO_ID)
        print("[CHAT-CMD] Connected! Monitoring for commands...", flush=True)
    except Exception as e:
        print(f"[CHAT-CMD] Connection failed: {e}", flush=True)
        _running = False
        return

    seen = set()
    while _running and chat.is_alive():
        try:
            for c in chat.get().sync_items():
                if c.id in seen:
                    continue
                seen.add(c.id)

                # Log all messages
                try:
                    with open(CHAT_LOG, 'a', encoding='utf-8') as f:
                        f.write(json.dumps({
                            'author': c.author.name,
                            'message': c.message,
                            'timestamp': c.datetime,
                            'id': c.id
                        }, ensure_ascii=False) + '\n')
                except:
                    pass

                # Parse commands
                parsed = parse_command(c.message)
                if parsed:
                    with _lock:
                        _command_queue.append({
                            'command': parsed[0],
                            'arg': parsed[1],
                            'author': c.author.name,
                            'time': time.time()
                        })
                    print(f"[CHAT-CMD] {c.author.name}: {parsed[0]} {parsed[1]}", flush=True)

            time.sleep(3)
        except Exception as e:
            print(f"[CHAT-CMD] Error: {e}", flush=True)
            time.sleep(10)

    print("[CHAT-CMD] Chat ended.", flush=True)
    _running = False

def start_chat_monitor(video_id=None):
    """Start the chat monitor in a background thread."""
    global _chat_thread, _running, VIDEO_ID
    if video_id:
        VIDEO_ID = video_id
    if _running:
        return
    _running = True
    _chat_thread = threading.Thread(target=_monitor_loop, daemon=True)
    _chat_thread.start()

def get_pending_commands(max_age_secs=300):
    """Drain and return all pending commands (up to max_age_secs old)."""
    now = time.time()
    results = []
    with _lock:
        while _command_queue:
            cmd = _command_queue.popleft()
            if now - cmd['time'] < max_age_secs:
                results.append(cmd)
    return results

def get_topic_suggestions(commands):
    """Extract topic suggestions from a list of commands."""
    return [c['arg'] for c in commands if c['command'] == '!topic' and c['arg']]

def get_mood_modifiers(commands):
    """Extract mood modifiers from commands."""
    moods = []
    for c in commands:
        if c['command'] == '!laugh':
            moods.append('funny')
        elif c['command'] == '!angry':
            moods.append('heated')
        elif c['command'] == '!roast':
            moods.append(f"roast {c['arg']}" if c['arg'] else 'roast')
        elif c['command'] == '!debate':
            moods.append('debate')
        elif c['command'] == '!wholesome':
            moods.append('wholesome')
        elif c['command'] == '!serious':
            moods.append('serious')
        elif c['command'] == '!hot-take':
            moods.append('hot-take')
    return moods
