"""
Scene Writer - AI-powered dialogue generator.
Writes scene scripts to the scenes/ folder for the stream pipeline to pick up.

Can be called standalone or by a sub-agent.

Usage:
  python scene_writer.py --count 5     # Generate 5 scenes
  python scene_writer.py --endless      # Keep generating forever
"""
import os
import sys
import json
import random
import time
import hashlib
from pathlib import Path

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

os.chdir(Path(__file__).parent)

# ============================================================
# SCENE TEMPLATES - Rich, varied conversation structures
# ============================================================

# Character personalities for more natural dialogue
BLUE_TRAITS = ["optimistic", "curious", "slightly nerdy", "enthusiastic"]
RED_TRAITS = ["sarcastic but kind", "pragmatic", "funny", "dry wit"]

# Scene types with different structures
SCENE_TYPES = [
    "debate",       # Characters disagree playfully
    "storytime",    # One tells a story, other reacts
    "quiz",         # One quizzes the other
    "news",         # They discuss "breaking news"
    "advice",       # One asks for life advice
    "what_if",      # Hypothetical scenarios
    "ranking",      # They rank things
    "confession",   # One admits something funny
]

# Massive topic pool
TOPICS = {
    "debate": [
        ("Is a hot dog a sandwich?", [
            ("I'm telling you, a hot dog IS a sandwich.", "That is the worst take I've ever heard."),
            ("It's bread with filling in the middle! That's a sandwich!", "By that logic, a taco is a sandwich too."),
            ("Well maybe it is!", "And a wrap? And a burrito? Where does it end?"),
            ("I've made my choice and I'm standing by it.", "You're standing on the wrong side of history my friend."),
        ]),
        ("Is water wet?", [
            ("Okay I need to settle this. Is water wet?", "Of course water is wet. It's literally the definition of wet."),
            ("Actually wet means covered in water. Water itself isn't covered in water.", "Every water molecule is surrounded by other water molecules!"),
            ("That's like saying fire is burned.", "That doesn't even make sense."),
            ("Exactly! Neither does saying water is wet!", "I need to lie down after this conversation."),
        ]),
        ("Cats versus dogs", [
            ("Let's settle the greatest debate of all time. Cats or dogs?", "Dogs. No contest. They love you unconditionally."),
            ("Cats are independent and low maintenance!", "Cats look at you like you're their servant."),
            ("That's called being regal.", "That's called being rude!"),
            ("At least cats don't eat homework.", "Fair point. Dogs will eat literally anything."),
        ]),
        ("Morning person or night owl", [
            ("Are you a morning person or a night owl?", "Night owl. Morning people scare me."),
            ("What's scary about waking up early?", "The fact that you CHOOSE to do it. That's unnatural."),
            ("But mornings are peaceful! Birds singing, sunrise...", "You know what else is peaceful? Sleep."),
            ("You're missing the best part of the day!", "The best part of the day is the part where I'm unconscious."),
        ]),
        ("Books versus movies", [
            ("Hot take: movies are better than books.", "You did NOT just say that on live television."),
            ("A movie gives you the whole story in two hours!", "A book gives you imagination, depth, inner monologue..."),
            ("I can eat popcorn during a movie.", "You can eat popcorn during a book too!"),
            ("It's not the same and you know it.", "Okay the popcorn point is actually valid."),
        ]),
    ],
    "storytime": [
        ("the time I got lost", [
            ("Let me tell you about the time I got completely lost.", "Oh no. What happened?"),
            ("I was using GPS and it told me to turn into a lake.", "And you did it?"),
            ("No! But I did end up in a cornfield somehow.", "How do you end up in a cornfield with GPS?"),
            ("Technology is not my friend apparently.", "Maybe try a paper map next time."),
        ]),
        ("my worst cooking disaster", [
            ("I tried to make a fancy dinner last week.", "This already sounds like a disaster."),
            ("I set off the smoke alarm three times.", "Three times! What were you making?"),
            ("Toast.", "You set off the smoke alarm three times making TOAST?"),
            ("The fourth time I ordered pizza.", "That was the right call."),
        ]),
        ("the embarrassing moment", [
            ("Want to hear my most embarrassing moment?", "Obviously yes."),
            ("I waved back at someone who wasn't waving at me.", "Oh no. Classic mistake."),
            ("Then I tried to play it off by stretching.", "The stretch recovery! Did it work?"),
            ("No. They saw everything. We made eye contact.", "I'm cringing and I wasn't even there."),
        ]),
    ],
    "quiz": [
        ("random trivia", [
            ("Quiz time! What's the longest river in the world?", "Easy. The Nile."),
            ("Actually some scientists now say it's the Amazon!", "Well some scientists are wrong!"),
            ("Next question: how many bones does a shark have?", "I'm going to say... a lot?"),
            ("Zero! Sharks have cartilage, not bones!", "Well now I feel like I know nothing."),
        ]),
        ("would you rather", [
            ("Would you rather be able to fly or be invisible?", "Fly. Definitely fly."),
            ("But invisibility! You could sneak into movie theaters!", "Or I could FLY there. Through the sky. Like a bird."),
            ("Okay new one. Would you rather fight one horse-sized duck or a hundred duck-sized horses?", "Who comes up with these questions?"),
            ("The internet. So which is it?", "The hundred small horses. I could just walk through them."),
        ]),
    ],
    "news": [
        ("local puppet news", [
            ("Breaking news from the puppet world!", "What happened now?"),
            ("Scientists have discovered that socks disappear in the dryer because of quantum physics.", "I always knew it wasn't my fault!"),
            ("In other news, a local puppet was seen jaywalking.", "That could be anyone. Definitely not me."),
            ("We have you on camera.", "That puppet looks nothing like me!"),
        ]),
        ("technology news", [
            ("In tech news, a new app lets you order food by thinking about it.", "That sounds made up."),
            ("It is! But wouldn't it be amazing?", "I'd accidentally order pizza every five minutes."),
            ("Also, scientists taught a robot to tell jokes.", "Were the jokes any good?"),
            ("They were terrible. So basically the robot is like you!", "Hey! My jokes are at LEAST average."),
        ]),
    ],
    "what_if": [
        ("what if you were president", [
            ("What would you do if you were president for a day?", "Free ice cream for everyone. Day one."),
            ("That's your only policy?", "It's a strong policy! Everyone likes ice cream."),
            ("What about people who are lactose intolerant?", "Free sorbet for them. I'm an inclusive leader."),
            ("You've got my vote.", "Thank you. Also, four day work weeks."),
        ]),
        ("what if animals could talk", [
            ("What if all animals could suddenly talk?", "First of all, my dog would expose all my secrets."),
            ("What secrets does your dog know?", "He knows how much cheese I eat when nobody's watching."),
            ("Cats would be so passive aggressive.", "Cats already are. They'd just have words for it now."),
            ("Imagine pigeons with opinions.", "I think pigeons already have opinions. Strong ones."),
        ]),
        ("what if gravity turned off", [
            ("What if gravity just stopped for one minute?", "Everything would float! Including us!"),
            ("I'd try to swim through the air.", "That's not how physics works."),
            ("Nothing about no gravity is how physics works!", "Good point. I'd grab onto something and hold on."),
            ("One minute of floating and then everything crashes back down.", "That's the part nobody thinks about!"),
        ]),
    ],
    "ranking": [
        ("best decades", [
            ("Let's rank the best decades. Go!", "The 90s. Best music, best movies, best cartoons."),
            ("I'd say the 80s. Neon everything!", "Neon is not a valid reason to rank a decade."),
            ("The 2000s had early internet. Peak internet.", "When the internet was fun and not just arguments?"),
            ("Exactly! Before everything got complicated.", "Okay I'll give you that one."),
        ]),
        ("best snacks", [
            ("What's the number one snack of all time?", "Chips and salsa. Not even close."),
            ("Over popcorn? Over nachos?", "Nachos are just fancy chips and salsa!"),
            ("What about chocolate?", "Chocolate is a dessert, not a snack. There's a difference."),
            ("That's a controversial take.", "I live for controversy!"),
        ]),
    ],
    "advice": [
        ("life advice", [
            ("I need some life advice.", "Oh boy. What's going on?"),
            ("How do you stay motivated?", "I don't. I just do things before I have time to think about it."),
            ("That doesn't sound like advice.", "It's the best advice! Overthinking is the enemy."),
            ("What about planning ahead?", "Planning is just organized overthinking. Just go for it!"),
        ]),
        ("social advice", [
            ("How do you make friends as an adult?", "Great question. I have no idea."),
            ("Helpful.", "I think you just find people who like the same weird stuff you do."),
            ("What if my weird stuff is really weird?", "Then your friends will be extra interesting."),
            ("That's actually a nice way to look at it.", "See? I give great advice!"),
        ]),
    ],
    "confession": [
        ("guilty pleasures", [
            ("I have a confession to make.", "This should be good."),
            ("I watch reality TV and I genuinely enjoy it.", "That's... actually not that bad."),
            ("I know every contestant's name from the last five seasons.", "Okay THAT's a problem."),
            ("Don't judge me! It's entertaining!", "I'm not judging. I watch cooking competitions religiously."),
        ]),
        ("secret habits", [
            ("Can I tell you something weird I do?", "I'm already concerned but go ahead."),
            ("I talk to my plants.", "A lot of people do that actually."),
            ("I give them names and backstories.", "Like what?"),
            ("My fern is named Gerald and he's a retired accountant.", "I think you might need to get out more."),
        ]),
    ],
}

OPENERS = [
    [{"character": 1, "text": "Welcome back everyone! Ready for another episode?"},
     {"character": 2, "text": "Let's do this! What's on the menu today?"}],
    [{"character": 2, "text": "Hey everyone! Glad you could join us!"},
     {"character": 1, "text": "We've got a fun one today!"}],
    [{"character": 1, "text": "Hello hello hello! The puppet show is back!"},
     {"character": 2, "text": "Did you miss us? Of course you did."}],
    [{"character": 1, "text": "Good to see you all again!"},
     {"character": 2, "text": "Another day, another conversation!"}],
    [{"character": 2, "text": "Welcome to the show that never ends!"},
     {"character": 1, "text": "Well, it ends eventually. But not yet!"}],
]

CLOSERS = [
    [{"character": 1, "text": "And that's a wrap for this episode!"},
     {"character": 2, "text": "See you in the next one! Stay awesome!"}],
    [{"character": 2, "text": "That was fun! Same time next episode?"},
     {"character": 1, "text": "Always! Thanks for watching everyone!"}],
    [{"character": 1, "text": "Well folks, that's all for now!"},
     {"character": 2, "text": "Don't go anywhere, we'll be right back!"}],
]

TRANSITIONS = [
    [{"character": 1, "text": "Alright, new topic!"},
     {"character": 2, "text": "Bring it on!"}],
    [{"character": 2, "text": "Speaking of random things..."},],
    [{"character": 1, "text": "You know what? Let's talk about something else."},],
    [{"character": 2, "text": "Okay switching gears!"},
     {"character": 1, "text": "I'm ready!"}],
]


def generate_scene(scene_id=None):
    """Generate a unique scene with multiple topics."""
    dialogue = []
    
    # Opener
    dialogue.extend(random.choice(OPENERS))
    
    # Pick 2-3 scene types and topics
    num_segments = random.randint(2, 3)
    used_types = random.sample(list(TOPICS.keys()), min(num_segments, len(TOPICS)))
    
    for i, stype in enumerate(used_types):
        topic_pool = TOPICS[stype]
        topic_name, exchanges = random.choice(topic_pool)
        
        # Add exchanges with some randomness in who says what
        for q, a in exchanges:
            if random.random() > 0.5:
                dialogue.append({"character": 1, "text": q})
                dialogue.append({"character": 2, "text": a})
            else:
                dialogue.append({"character": 2, "text": q})
                dialogue.append({"character": 1, "text": a})
        
        if i < len(used_types) - 1:
            dialogue.extend(random.choice(TRANSITIONS))
    
    # Closer
    dialogue.extend(random.choice(CLOSERS))
    
    return dialogue


def write_scenes(output_dir='scenes', count=1):
    """Write scene scripts to the output directory."""
    os.makedirs(output_dir, exist_ok=True)
    
    written = []
    for i in range(count):
        scene = generate_scene()
        
        # Unique filename based on content
        content_hash = hashlib.md5(json.dumps(scene).encode()).hexdigest()[:8]
        timestamp = int(time.time())
        filename = f"scene_{timestamp}_{content_hash}.json"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w') as f:
            json.dump(scene, f, indent=2)
        
        written.append(filepath)
        print(f"  Scene {i+1}: {len(scene)} lines -> {filename}", flush=True)
    
    return written


def endless_writer(output_dir='scenes', interval=60):
    """Continuously generate new scenes."""
    print("=== Endless Scene Writer ===", flush=True)
    print(f"Writing scenes to {output_dir}/", flush=True)
    print(f"New scene every {interval}s", flush=True)
    
    count = 0
    while True:
        count += 1
        print(f"\nGenerating scene {count}...", flush=True)
        write_scenes(output_dir, count=1)
        
        # Don't let too many pile up
        existing = sorted(Path(output_dir).glob('scene_*.json'))
        if len(existing) > 20:
            # Remove oldest
            for old in existing[:-20]:
                old.unlink()
                print(f"  Cleaned up old scene: {old.name}", flush=True)
        
        time.sleep(interval)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=5)
    parser.add_argument('--endless', action='store_true')
    parser.add_argument('--dir', type=str, default='scenes')
    parser.add_argument('--interval', type=int, default=60)
    args = parser.parse_args()
    
    if args.endless:
        endless_writer(args.dir, args.interval)
    else:
        print(f"Generating {args.count} scenes...", flush=True)
        write_scenes(args.dir, args.count)
        print("Done!", flush=True)
