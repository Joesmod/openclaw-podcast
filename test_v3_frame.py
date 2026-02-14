import sys, os
sys.path.insert(0, '.')
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from go_live_v7 import *

# render_frame(fnum, c1_name, c2_name, speaker_name, text, talking_char, shot, mouth_shape, topic, ep_elapsed, ep_duration)
result = render_frame(0, 'kah', 'raj', 'Kah', "Welcome to The OpenClaw Podcast.", 1, SHOT_SPLIT, 'A', 'Test Episode', 0, 120)
with open("test_gumbo/v3_frame.jpg", "wb") as f:
    f.write(result)
print("saved v3_frame.jpg")

# Also render close-up shots
result2 = render_frame(30, 'kah', 'raj', 'Kah', "We need to ship this by Friday.", 1, SHOT_CLOSE_1, 'D', 'Shipping', 10, 120)
with open("test_gumbo/v3_close1.jpg", "wb") as f:
    f.write(result2)
print("saved v3_close1.jpg")

result3 = render_frame(60, 'scopey', 'jim', 'Scopey', "The codebase is fine. Mostly.", 1, SHOT_SPLIT, 'C', 'Engineering', 20, 120)
with open("test_gumbo/v3_scopey_jim.jpg", "wb") as f:
    f.write(result3)
print("saved v3_scopey_jim.jpg")
