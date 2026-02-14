"""
Story Engine - Joseph Campbell's Hero's Journey for endless puppet narratives.
Cycles through the 12 stages, each stage generates 2-3 episodes, then loops
with a new story theme.

The 12 Stages:
1. Ordinary World - Characters in their normal life
2. Call to Adventure - Something disrupts their world
3. Refusal of the Call - Doubt and hesitation
4. Meeting the Mentor - Wisdom or encouragement appears
5. Crossing the Threshold - Committing to the journey
6. Tests, Allies, Enemies - Challenges and new dynamics
7. Approach to the Inmost Cave - Preparing for the big challenge
8. The Ordeal - The major crisis
9. The Reward - Victory and what was gained
10. The Road Back - Returning with consequences
11. The Resurrection - Final test, transformation
12. Return with the Elixir - Back home, changed forever
"""
import random
import json
import os

# Story themes that cycle endlessly
STORY_THEMES = [
    {
        "title": "The Lost Treasure of Channel 42",
        "setting": "an abandoned TV station",
        "mcguffin": "a legendary golden remote control",
        "villain": "the Static King",
        "mentor_name": "Old Man Antenna",
        "stakes": "all entertainment will be lost forever",
    },
    {
        "title": "Journey to the Edge of the Internet",
        "setting": "the digital frontier",
        "mcguffin": "the last original meme",
        "villain": "the Algorithm",
        "mentor_name": "Dial-Up Dan",
        "stakes": "the internet will become nothing but ads",
    },
    {
        "title": "The Great Pizza Quest",
        "setting": "a world where pizza has vanished",
        "mcguffin": "the Sacred Recipe",
        "villain": "Baron Von Broccoli",
        "mentor_name": "Chef Pepperoni",
        "stakes": "pizza will be gone forever",
    },
    {
        "title": "Escape from Monday",
        "setting": "a time loop stuck on Monday",
        "mcguffin": "the Weekend Key",
        "villain": "Captain Alarm Clock",
        "mentor_name": "Friday the Wise",
        "stakes": "it will be Monday forever",
    },
    {
        "title": "The Music Box Mystery",
        "setting": "a world where music has gone silent",
        "mcguffin": "the Universal Chord",
        "villain": "DJ Silence",
        "mentor_name": "Maestro Echo",
        "stakes": "no one will ever hear music again",
    },
    {
        "title": "Battle for the Last Bookstore",
        "setting": "a city where all books are disappearing",
        "mcguffin": "the Infinite Story",
        "villain": "The Blank Page",
        "mentor_name": "Librarian Rex",
        "stakes": "all stories will be forgotten",
    },
    {
        "title": "The Dream Heist",
        "setting": "the realm of dreams",
        "mcguffin": "the Lucid Crystal",
        "villain": "the Nightmare Baron",
        "mentor_name": "Sandman Sophie",
        "stakes": "everyone will have nightmares forever",
    },
    {
        "title": "Race to Save the Sun",
        "setting": "a world falling into eternal night",
        "mcguffin": "the Solar Spark",
        "villain": "Lord Darkness",
        "mentor_name": "Dawn the Ancient",
        "stakes": "the sun will never rise again",
    },
    {
        "title": "The Code That Ate the World",
        "setting": "a glitching simulation",
        "mcguffin": "the Source Code of Reality",
        "villain": "the Recursion Demon",
        "mentor_name": "Professor Debugger",
        "stakes": "reality itself will crash and reboot",
    },
    {
        "title": "The Last Laugh",
        "setting": "a world where humor has been outlawed",
        "mcguffin": "the Original Joke",
        "villain": "Chancellor Serious",
        "mentor_name": "The Comedian Ghost",
        "stakes": "nobody will ever laugh again",
    },
    {
        "title": "Voyage to the Bottom of the Cloud",
        "setting": "the physical underbelly of the internet",
        "mcguffin": "the Master Password",
        "villain": "the Firewall Titan",
        "mentor_name": "Old Modem Mary",
        "stakes": "all human knowledge will be encrypted forever",
    },
    {
        "title": "The Flavor Conspiracy",
        "setting": "a world where all food tastes the same",
        "mcguffin": "the Spice of Life",
        "villain": "Overlord Bland",
        "mentor_name": "Chef Saffron the Elder",
        "stakes": "taste itself will cease to exist",
    },
    {
        "title": "The Gravity Heist",
        "setting": "a floating city losing its anchor",
        "mcguffin": "Newton's Lost Apple",
        "villain": "Captain Freefall",
        "mentor_name": "Professor Tether",
        "stakes": "everything will drift into space forever",
    },
    # Added 2026-02-10
    {
        "title": "The Color Thief",
        "setting": "a world slowly turning monochrome",
        "mcguffin": "the Prism of Origins",
        "villain": "The Grey Queen",
        "mentor_name": "Old Painter Iris",
        "stakes": "all color will be drained from existence",
    },
    {
        "title": "Operation Nap Time",
        "setting": "a society where no one can fall asleep",
        "mcguffin": "the Lullaby Frequency",
        "villain": "The Insomnia Engine",
        "mentor_name": "Dr. Pillow",
        "stakes": "humanity will go mad from sleep deprivation",
    },
    {
        "title": "The Meme That Broke Reality",
        "setting": "a fractured timeline caused by a viral meme",
        "mcguffin": "the Original Screenshot",
        "villain": "The Repost Lord",
        "mentor_name": "Ancient Admin",
        "stakes": "every timeline will merge into pure chaos",
    },
]

# Dialogue templates for each stage of the journey
STAGE_TEMPLATES = {
    "ordinary_world": [
        lambda t: [
            {"character": 1, "text": "You know what I love about our life?"},
            {"character": 2, "text": "That nothing exciting ever happens?"},
            {"character": 1, "text": "Exactly! It's peaceful. Predictable. Perfect."},
            {"character": 2, "text": "I don't know. Sometimes I feel like something is missing."},
            {"character": 1, "text": "Missing? We have everything we need right here!"},
            {"character": 2, "text": "Maybe. But have you noticed things have been a little... weird lately?"},
            {"character": 1, "text": "Weird how?"},
            {"character": 2, "text": f"Like {t['setting']} appearing out of nowhere. That's not normal."},
            {"character": 1, "text": "You worry too much. Everything is fine."},
            {"character": 2, "text": "If you say so. But I have a feeling things are about to change."},
        ],
        lambda t: [
            {"character": 2, "text": "Another beautiful day in paradise!"},
            {"character": 1, "text": "Is it though? I've been feeling restless lately."},
            {"character": 2, "text": "Restless? You? Mister 'I love routine'?"},
            {"character": 1, "text": "I know, I know. But something feels off. Can you feel it?"},
            {"character": 2, "text": "Now that you mention it... things have been strange."},
            {"character": 1, "text": f"I heard rumors about {t['setting']}. People are talking."},
            {"character": 2, "text": "Probably nothing. Let's just enjoy our day."},
            {"character": 1, "text": "You're right. What could possibly go wrong?"},
        ],
    ],
    "call_to_adventure": [
        lambda t: [
            {"character": 2, "text": "Did you hear the news?!"},
            {"character": 1, "text": "What news? Why are you so worked up?"},
            {"character": 2, "text": f"They say {t['stakes']}!"},
            {"character": 1, "text": "What?! That can't be true!"},
            {"character": 2, "text": f"It IS true! And apparently {t['mcguffin']} is the only thing that can stop it."},
            {"character": 1, "text": f"The {t['mcguffin']}? That's just a legend!"},
            {"character": 2, "text": "Legend or not, someone has to find it. And I think it should be us."},
            {"character": 1, "text": "Us?! We're not heroes! We're just... us!"},
            {"character": 2, "text": "Maybe that's exactly why it has to be us."},
            {"character": 1, "text": "I need to sit down and think about this."},
        ],
        lambda t: [
            {"character": 1, "text": "Something terrible has happened."},
            {"character": 2, "text": "How terrible are we talking?"},
            {"character": 1, "text": f"{t['villain']} has made a move. If we don't act, {t['stakes']}."},
            {"character": 2, "text": "Oh no. That's really bad."},
            {"character": 1, "text": f"There's only one hope. We need to find {t['mcguffin']}."},
            {"character": 2, "text": "Where is it?"},
            {"character": 1, "text": f"Deep in {t['setting']}. It won't be easy."},
            {"character": 2, "text": "Nothing worth doing ever is. When do we leave?"},
        ],
    ],
    "refusal": [
        lambda t: [
            {"character": 1, "text": "I've been thinking about what you said. About the quest."},
            {"character": 2, "text": "And?"},
            {"character": 1, "text": "I don't think I can do it. I'm scared."},
            {"character": 2, "text": "Scared? Of what exactly?"},
            {"character": 1, "text": f"Of {t['villain']}! Of failing! Of everything!"},
            {"character": 2, "text": "I'm scared too. But what happens if we do nothing?"},
            {"character": 1, "text": f"Then {t['stakes']}. I know, I know."},
            {"character": 2, "text": "We don't have to be brave. We just have to show up."},
            {"character": 1, "text": "That's... actually kind of wise."},
            {"character": 2, "text": "I have my moments."},
        ],
    ],
    "meeting_mentor": [
        lambda t: [
            {"character": 2, "text": "Who is THAT?"},
            {"character": 1, "text": f"That's {t['mentor_name']}! I've heard stories about them!"},
            {"character": 2, "text": "They look... intense."},
            {"character": 1, "text": f"Legend says {t['mentor_name']} once faced {t['villain']} and survived."},
            {"character": 2, "text": "What did they tell you?"},
            {"character": 1, "text": f"They said the path to {t['mcguffin']} requires courage, not strength."},
            {"character": 2, "text": "That's either really profound or really unhelpful."},
            {"character": 1, "text": "They also said to trust each other no matter what."},
            {"character": 2, "text": "Well, I trust you. Even when you're being ridiculous."},
            {"character": 1, "text": "Thanks. I think."},
        ],
    ],
    "crossing_threshold": [
        lambda t: [
            {"character": 1, "text": f"This is it. Once we enter {t['setting']}, there's no turning back."},
            {"character": 2, "text": "Are you ready?"},
            {"character": 1, "text": "No. But let's do it anyway."},
            {"character": 2, "text": "That's the spirit! Sort of."},
            {"character": 1, "text": "Everything looks different on this side."},
            {"character": 2, "text": "It feels different too. Like the air itself is watching us."},
            {"character": 1, "text": "That's either poetic or terrifying."},
            {"character": 2, "text": "Why not both? Let's keep moving."},
        ],
    ],
    "tests_allies": [
        lambda t: [
            {"character": 2, "text": "Watch out! Did you see that?!"},
            {"character": 1, "text": f"It's one of {t['villain']}'s traps! Stay close!"},
            {"character": 2, "text": "How do we get past it?"},
            {"character": 1, "text": f"Remember what {t['mentor_name']} said. Courage, not strength."},
            {"character": 2, "text": "Right. Okay. I'll go first."},
            {"character": 1, "text": "You're braver than you think, you know that?"},
            {"character": 2, "text": "I'm choosing not to think about it actually."},
            {"character": 1, "text": "That works too! Let's go!"},
            {"character": 2, "text": "We made it! That wasn't so bad!"},
            {"character": 1, "text": "Easy for you to say. My legs are still shaking."},
        ],
        lambda t: [
            {"character": 1, "text": f"The deeper we go into {t['setting']}, the stranger things get."},
            {"character": 2, "text": "I've noticed. The walls seem to move when we're not looking."},
            {"character": 1, "text": "At least we have each other. Can you imagine doing this alone?"},
            {"character": 2, "text": "I'd have turned back on day one."},
            {"character": 1, "text": "Me too. That's why we make a good team."},
            {"character": 2, "text": "The best team. Now which way do we go?"},
            {"character": 1, "text": "I say left."},
            {"character": 2, "text": "I say right. Of course."},
            {"character": 1, "text": "Let's flip a coin."},
            {"character": 2, "text": "We don't have a coin."},
            {"character": 1, "text": "Then left it is!"},
        ],
    ],
    "approach_cave": [
        lambda t: [
            {"character": 2, "text": f"I can feel it. We're getting close to {t['mcguffin']}."},
            {"character": 1, "text": f"I can feel something else too. {t['villain']} is near."},
            {"character": 2, "text": "Are you sure?"},
            {"character": 1, "text": "The shadows are getting darker. That's always a sign."},
            {"character": 2, "text": "What's our plan?"},
            {"character": 1, "text": "Honestly? I was hoping you had one."},
            {"character": 2, "text": "My plan is to not die. Pretty solid plan if you ask me."},
            {"character": 1, "text": "I like it. Simple. Direct. Let's add 'get the thing' to that."},
            {"character": 2, "text": "Plan upgraded. Don't die AND get the thing."},
        ],
    ],
    "ordeal": [
        lambda t: [
            {"character": 1, "text": f"There it is! {t['mcguffin']}! Right there!"},
            {"character": 2, "text": f"And there's {t['villain']}. Standing right in front of it."},
            {"character": 1, "text": "Of course. It was never going to be easy."},
            {"character": 2, "text": f"{t['villain']} sees us! What do we do?!"},
            {"character": 1, "text": "We do what we came here to do. Together."},
            {"character": 2, "text": "Together. Right. Even though I'm absolutely terrified."},
            {"character": 1, "text": "Me too. On three?"},
            {"character": 2, "text": "On three. One... two..."},
            {"character": 1, "text": "THREE!"},
            {"character": 2, "text": "That was the scariest thing I've ever done!"},
            {"character": 1, "text": "But we did it! We actually did it!"},
        ],
    ],
    "reward": [
        lambda t: [
            {"character": 2, "text": f"I can't believe we have {t['mcguffin']}. It's real. It's actually real."},
            {"character": 1, "text": "We did the impossible. How do you feel?"},
            {"character": 2, "text": "Like a completely different person than when we started."},
            {"character": 1, "text": "That's because you ARE a different person. We both are."},
            {"character": 2, "text": f"Do you think {t['villain']} will come back?"},
            {"character": 1, "text": "Maybe. But we'll be ready this time."},
            {"character": 2, "text": "I'm proud of us. Is that weird to say?"},
            {"character": 1, "text": "Not weird at all. I'm proud of us too."},
        ],
    ],
    "road_back": [
        lambda t: [
            {"character": 1, "text": "The journey home feels different than the journey there."},
            {"character": 2, "text": "Because we're different. We've seen things. Done things."},
            {"character": 1, "text": "Think anyone will believe us?"},
            {"character": 2, "text": f"We have {t['mcguffin']}. That's all the proof we need."},
            {"character": 1, "text": "I miss home. But I'll also miss this."},
            {"character": 2, "text": "The adventure? Or the constant fear of dying?"},
            {"character": 1, "text": "The adventure part. Definitely not the dying part."},
            {"character": 2, "text": "Agreed. Let's get home."},
        ],
    ],
    "resurrection": [
        lambda t: [
            {"character": 2, "text": "Wait. Something's wrong. Do you feel that?"},
            {"character": 1, "text": f"{t['villain']} is back! One last attack!"},
            {"character": 2, "text": "No! We already beat them!"},
            {"character": 1, "text": "This is the final test. Everything we've learned comes down to this."},
            {"character": 2, "text": "Then let's use everything we've got."},
            {"character": 1, "text": f"Remember what {t['mentor_name']} said. Courage. Trust."},
            {"character": 2, "text": "I trust you with my life. Let's finish this."},
            {"character": 1, "text": "For everything we care about!"},
            {"character": 2, "text": "It's over. It's really over this time."},
            {"character": 1, "text": "We're not just survivors. We're heroes."},
        ],
    ],
    "return_elixir": [
        lambda t: [
            {"character": 1, "text": "Home sweet home. It looks the same but feels so different."},
            {"character": 2, "text": "That's because WE'RE different."},
            {"character": 1, "text": f"We saved everyone. No more worrying about {t['stakes']}."},
            {"character": 2, "text": f"And {t['mcguffin']} is safe where it belongs."},
            {"character": 1, "text": "Think we'll ever go on another adventure?"},
            {"character": 2, "text": "Honestly? I kind of hope so."},
            {"character": 1, "text": "Me too. But maybe after a nap first."},
            {"character": 2, "text": "A very long nap. We earned it."},
            {"character": 1, "text": "To us. And to whatever comes next."},
            {"character": 2, "text": "To us. The greatest team in puppet history."},
        ],
    ],
}

STAGE_ORDER = [
    "ordinary_world", "call_to_adventure", "refusal", "meeting_mentor",
    "crossing_threshold", "tests_allies", "approach_cave", "ordeal",
    "reward", "road_back", "resurrection", "return_elixir"
]

STAGE_NAMES = {
    "ordinary_world": "The Ordinary World",
    "call_to_adventure": "The Call to Adventure",
    "refusal": "Refusal of the Call",
    "meeting_mentor": "Meeting the Mentor",
    "crossing_threshold": "Crossing the Threshold",
    "tests_allies": "Tests, Allies & Enemies",
    "approach_cave": "Approach to the Cave",
    "ordeal": "The Ordeal",
    "reward": "The Reward",
    "road_back": "The Road Back",
    "resurrection": "The Resurrection",
    "return_elixir": "Return with the Elixir",
}


class StoryEngine:
    def __init__(self):
        self.theme_idx = 0
        self.stage_idx = 0
        self.current_theme = None
        self._pick_theme()
    
    def _pick_theme(self):
        self.current_theme = STORY_THEMES[self.theme_idx % len(STORY_THEMES)]
        self.theme_idx += 1
        self.stage_idx = 0
    
    def generate_episode(self):
        """Generate the next episode in the current story arc."""
        if self.stage_idx >= len(STAGE_ORDER):
            self._pick_theme()  # Start a new story
        
        stage_key = STAGE_ORDER[self.stage_idx]
        stage_name = STAGE_NAMES[stage_key]
        theme = self.current_theme
        
        # Pick a template for this stage
        templates = STAGE_TEMPLATES[stage_key]
        template_fn = random.choice(templates)
        dialogue = template_fn(theme)
        
        # Add story title card as first lines
        title_lines = [
            {"character": 1, "text": f"Chapter {self.stage_idx + 1}: {stage_name}"},
            {"character": 2, "text": f"From our story: {theme['title']}"},
        ]
        
        self.stage_idx += 1
        
        return title_lines + dialogue


# Global story engine instance
_engine = StoryEngine()

def generate_story_episode():
    """Generate the next episode from the ongoing story."""
    return _engine.generate_episode()


if __name__ == '__main__':
    engine = StoryEngine()
    for i in range(14):  # Full cycle + 2 into next story
        ep = engine.generate_episode()
        print(f"\nEpisode {i+1} ({len(ep)} lines):")
        for line in ep:
            name = "Blue" if line['character'] == 1 else "Red"
            print(f"  {name}: {line['text']}")
