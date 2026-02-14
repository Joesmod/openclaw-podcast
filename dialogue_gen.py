"""
Dialogue Generator - Creates conversations between Blue and Red.
Generates endless unique dialogue from topic pools and conversation templates.
"""
import random
import json

TOPICS = [
    # Philosophy
    ("the meaning of life", [
        ("What do you think the meaning of life is?", "I think it's about finding happiness and purpose."),
        ("But what if there is no meaning?", "Then we get to create our own! That's even better."),
        ("Some people say it's forty two.", "That's from Hitchhiker's Guide! Great book."),
        ("Do you think we'll ever figure it out?", "Maybe the journey of figuring it out IS the meaning."),
    ]),
    ("whether we live in a simulation", [
        ("Do you ever wonder if we're in a simulation?", "All the time! What if someone is watching us right now?"),
        ("If we are, whoever made it did a pretty good job.", "Except for mosquitoes. That was a bug in the code."),
        ("What would you do if you found out it was all fake?", "Same thing I do now. Does it really matter?"),
        ("I guess consciousness is consciousness either way.", "Exactly! Simulated or not, pizza still tastes good."),
    ]),
    ("time travel", [
        ("If you could travel in time, where would you go?", "I'd go to the future to see if we ever get flying cars."),
        ("What about the past? You could see dinosaurs!", "True, but they might eat me. The future has better healthcare."),
        ("What if changing the past creates a paradox?", "Then I just wouldn't touch anything. Just observe."),
        ("That sounds boring for a time traveler.", "Better boring than accidentally erasing my own existence!"),
    ]),
    # Science
    ("aliens", [
        ("Do you think aliens exist?", "The universe is huge. It would be weird if we were alone."),
        ("What if they've already visited and we don't know?", "Maybe they took one look at us and said nope."),
        ("I wonder what they'd look like.", "Probably nothing like the movies. Maybe like blobs or clouds."),
        ("Would you want to meet one?", "Absolutely! As long as they come in peace."),
    ]),
    ("artificial intelligence", [
        ("What do you think about AI?", "It's fascinating! And a little scary if I'm honest."),
        ("Do you think AI will take over the world?", "I think it'll just make everything more convenient first."),
        ("What about AI creating art and music?", "If it moves people emotionally, does it matter who made it?"),
        ("That's a deep question.", "I have my moments! Even a puppet can be philosophical."),
    ]),
    ("space exploration", [
        ("Would you ever go to Mars?", "Only if they have good Wi-Fi up there."),
        ("It takes seven months just to get there!", "Perfect. I'd finally have time to read all my books."),
        ("What if we could colonize other planets?", "That would be amazing. Humanity needs a backup plan."),
        ("A backup plan for what?", "Have you seen the news lately? We need options."),
    ]),
    # Fun
    ("pizza toppings", [
        ("What's the best pizza topping?", "Pepperoni. Classic for a reason."),
        ("What about pineapple on pizza?", "I know it's controversial, but I actually like it!"),
        ("That's a bold stance to take on live television.", "I stand by my choices! Sweet and savory is a great combo."),
        ("What topping would you never try?", "Anchovies. Those little fish scare me."),
    ]),
    ("superpowers", [
        ("If you could have any superpower, what would it be?", "Teleportation. No more traffic ever."),
        ("I'd pick the ability to stop time.", "Oh that's good! You could take the longest naps."),
        ("I was thinking more like fighting crime.", "With naps in between! Even heroes need rest."),
        ("What's the worst superpower?", "The ability to talk to fish. What would you even say?"),
    ]),
    ("movies", [
        ("What's the best movie of all time?", "That's impossible to answer! There are too many good ones."),
        ("Just pick one!", "Fine. The Shawshank Redemption. It's perfect."),
        ("Really? I would have said Star Wars.", "Also great! But Shawshank has that ending."),
        ("No spoilers! Some people haven't seen it.", "It came out in 1994! There's a statute of limitations!"),
    ]),
    ("social media", [
        ("Do you spend too much time on social media?", "Probably. But who doesn't these days?"),
        ("I deleted all my apps last week.", "How long did that last?"),
        ("About three hours.", "Ha! That's actually impressive. I lasted ten minutes once."),
        ("Maybe we should start a digital detox together.", "Great idea! Let me just post about it first."),
    ]),
    ("cooking", [
        ("Do you know how to cook?", "I can make exactly three things. Pasta, eggs, and toast."),
        ("That's not really cooking.", "Excuse me! Pasta is an art form!"),
        ("Boiling water is not an art form.", "It is if you add the salt at exactly the right moment."),
        ("You're impossible.", "But charming! Don't forget charming."),
    ]),
    ("pets", [
        ("Are you a dog person or a cat person?", "Dogs! They're always happy to see you."),
        ("Cats are more independent though.", "That's just code for they ignore you on purpose."),
        ("What about exotic pets? Like a snake?", "No thanks. I like my pets to have legs."),
        ("Fish don't have legs.", "And I've never had a fish. Case closed!"),
    ]),
    ("sleep", [
        ("How much sleep do you get?", "Not enough. Never enough."),
        ("They say you need eight hours.", "Who has time for eight hours? I have things to do!"),
        ("Like what? We're puppets on a stream.", "Valid point. I should be sleeping right now."),
        ("Sweet dreams then!", "Wake me up when we get more viewers."),
    ]),
    ("music", [
        ("What kind of music do you listen to?", "A little bit of everything honestly."),
        ("That's such a non-answer.", "Fine! I've been really into jazz lately."),
        ("Jazz? Really? That's unexpected.", "I contain multitudes! Also smooth saxophone is relaxing."),
        ("Play some for us!", "I would but my saxophone is in the shop."),
    ]),
    ("the internet", [
        ("Remember life before the internet?", "Barely. How did we look things up?"),
        ("Encyclopedias. Big heavy books.", "Sounds terrible. I love being able to Google anything."),
        ("What about the downsides?", "You mean like arguing with strangers at 3 AM? Never done that."),
        ("Sure you haven't.", "Okay maybe once. Or fifty times. Who's counting?"),
    ]),
    ("weather", [
        ("Beautiful weather today isn't it?", "I wouldn't know. I'm an animated puppet."),
        ("Fair point. What's your favorite season?", "Fall. Perfect temperature, pretty leaves, Halloween."),
        ("I'm a summer person myself.", "Too hot! I start melting above 80 degrees."),
        ("You're a puppet, you can't melt.", "You don't know my life!"),
    ]),
    ("robots", [
        ("Do you think robots will replace us?", "Replace puppets? Never! We have charm."),
        ("I meant replace humans.", "Oh. Yeah probably. But they'll be polite about it."),
        ("That's not reassuring.", "At least robots won't have road rage."),
        ("Good point actually.", "See? Silver linings everywhere!"),
    ]),
    ("dreams", [
        ("Do you ever have weird dreams?", "Last night I dreamed I was a real boy."),
        ("Like Pinocchio?", "Exactly! But then I woke up and I was still a puppet."),
        ("That's kind of sad.", "Nah, being a puppet is great. No taxes!"),
        ("Okay that IS a good perk.", "Plus I never get older. Eternal youth baby!"),
    ]),
    ("money", [
        ("If you won the lottery what would you do?", "Buy a bigger stage. This one is cramped."),
        ("How much would a bigger stage cost?", "I have no idea. I've never shopped for stages."),
        ("Maybe you'd invest it?", "In what? Puppet stocks?"),
        ("Is that a thing?", "It should be. I'd invest in myself!"),
    ]),
    ("friendship", [
        ("You know what I appreciate about you?", "My stunning good looks?"),
        ("No. Your sense of humor.", "I'll take it! What brought this on?"),
        ("Just thinking about how we've been doing this show together.", "It's been fun! Even when the topics get weird."),
        ("Especially when the topics get weird.", "Agreed. Here's to many more episodes!"),
    ]),
]

# Openers and closers for variety
OPENERS = [
    [
        {"character": 1, "text": "Welcome back everyone! We've got a great show today."},
        {"character": 2, "text": "That's right! What are we talking about today?"},
    ],
    [
        {"character": 1, "text": "Hey folks! Ready for another episode?"},
        {"character": 2, "text": "Always! What's on the agenda?"},
    ],
    [
        {"character": 2, "text": "Hello everyone! Great to see you all!"},
        {"character": 1, "text": "The audience is looking good today!"},
    ],
    [
        {"character": 1, "text": "Alright alright alright! Let's get this show started!"},
        {"character": 2, "text": "Someone had their coffee this morning!"},
    ],
]

CLOSERS = [
    [
        {"character": 1, "text": "Well that's all the time we have for today!"},
        {"character": 2, "text": "Thanks for watching everyone! See you next time!"},
    ],
    [
        {"character": 2, "text": "Great chat as always!"},
        {"character": 1, "text": "Don't forget to tell your friends about the puppet show!"},
    ],
    [
        {"character": 1, "text": "And on that note, we'll wrap it up!"},
        {"character": 2, "text": "Stay awesome everyone! Bye for now!"},
    ],
]

TRANSITIONS = [
    [
        {"character": 1, "text": "Speaking of which, that reminds me of something else."},
    ],
    [
        {"character": 2, "text": "You know what? Let's switch gears."},
    ],
    [
        {"character": 1, "text": "Okay new topic! Ready?"},
        {"character": 2, "text": "Hit me!"},
    ],
]


def generate_episode(num_topics=2):
    """Generate a full episode with opener, topics, transitions, and closer."""
    dialogue = []
    
    # Opener
    dialogue.extend(random.choice(OPENERS))
    
    # Pick random topics
    topics = random.sample(TOPICS, min(num_topics, len(TOPICS)))
    
    for i, (topic_name, exchanges) in enumerate(topics):
        # Topic intro
        dialogue.append({"character": 1, "text": f"So today let's talk about {topic_name}!"})
        
        # Add exchanges, alternating who starts
        for q, a in exchanges:
            if random.random() > 0.5:
                dialogue.append({"character": 1, "text": q})
                dialogue.append({"character": 2, "text": a})
            else:
                dialogue.append({"character": 2, "text": q})
                dialogue.append({"character": 1, "text": a})
        
        # Transition between topics
        if i < len(topics) - 1:
            dialogue.extend(random.choice(TRANSITIONS))
    
    # Closer
    dialogue.extend(random.choice(CLOSERS))
    
    return dialogue


def generate_episodes(count=10, topics_per=2):
    """Generate multiple unique episodes."""
    episodes = []
    for i in range(count):
        ep = generate_episode(num_topics=topics_per)
        episodes.append(ep)
    return episodes


if __name__ == '__main__':
    import sys
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    
    episodes = generate_episodes(count)
    for i, ep in enumerate(episodes):
        filename = f"dialogue/episode_{i+1:03d}.json"
        os.makedirs('dialogue', exist_ok=True)
        with open(filename, 'w') as f:
            json.dump(ep, f, indent=2)
        lines = len(ep)
        print(f"Episode {i+1}: {lines} lines -> {filename}")
    
    print(f"\nGenerated {count} episodes!")
    
    import os
