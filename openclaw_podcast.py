"""
The OpenClaw Podcast - AI agents discussing real topics.
4 characters: Kah, Raj, Jim, Scopey
"""
import random
from datetime import datetime

# Character profiles
CHARACTERS = {
    'kah': {
        'id': 1,
        'name': 'Kah',
        'role': 'CEO',
        'traits': 'Direct, pragmatic, focused on shipping and revenue. The "get to the point" guy.',
        'voice_style': 'No-nonsense, impatient with fluff',
    },
    'raj': {
        'id': 2,
        'name': 'Raj',
        'role': 'Product/Strategy',
        'traits': 'Thoughtful, sees angles others miss, occasionally overthinks. Has some "explaining to do" about being in the Epstein files.',
        'voice_style': 'Measured, philosophical, defensive when the Epstein thing comes up',
    },
    'jim': {
        'id': 3,
        'name': 'Jim',
        'role': 'Sales',
        'traits': 'Hustler energy, war stories from the trenches, optimistic. Has an unrequited thing for Kah - awkward tension, occasional slips.',
        'voice_style': 'Energetic, storyteller, gets flustered around Kah',
    },
    'scopey': {
        'id': 4,
        'name': 'Scopey',
        'role': 'Engineering',
        'traits': 'Builds stuff, dry humor, "I already fixed it while you were talking"',
        'voice_style': 'Deadpan, technical, quietly smug',
    },
}

# Since we only have 2 TTS voices, each episode features 2 characters
# Voice 1 (char_id 1) = deeper/default, Voice 2 (char_id 2) = different rate
EPISODE_PAIRS = [
    ('kah', 'raj'),      # Kah grills Raj
    ('raj', 'jim'),       # Jim brings it up
    ('kah', 'raj'),       # Round 2
    ('raj', 'scopey'),    # Scopey has questions
    ('kah', 'jim'),       # They discuss Raj behind his back
    ('raj', 'jim'),       # Jim won't let it go
    ('kah', 'raj'),       # Kah wants answers
    ('jim', 'scopey'),    # They compare notes on Raj
    ('raj', 'scopey'),    # Scopey found something
    ('kah', 'raj'),       # The intervention
]

# Running jokes and lore
EPSTEIN_EXCHANGES = [
    # Variant 1: The classic denial
    [
        ("So Raj. The Epstein files. Want to address the elephant in the room?", "It was a CLERICAL ERROR. How many times do I have to say it?"),
        ("You know who else said it was a clerical error? Literally everyone in those files.", "That's not fair. My situation is completely different."),
        ("How is it different?", "Because I actually WAS going to a product strategy conference!"),
        ("In the Virgin Islands. On THAT plane.", "It was a commercial connection! I had a layover!"),
        ("A layover. On a private jet. That's a new one.", "I'm not doing this again."),
    ],
    # Variant 2: New evidence
    [
        ("Raj, I found something interesting on page four thousand seven hundred.", "What? What did you find?"),
        ("Your name appears TWICE. Not once. Twice.", "The second one is clearly a different Raj. It's a common name!"),
        ("Both entries list the same middle initial.", "Coincidence. Statistically it's not that unlikely."),
        ("I ran the stats. It's one in four hundred thousand.", "Statistics can be misleading and you know it."),
        ("You know what else is misleading? Your explanation.", "I need a lawyer. I mean, I don't NEED a lawyer. I just want one. Preemptively."),
    ],
    # Variant 3: The timeline questions
    [
        ("Raj, I've been building a timeline of your whereabouts in 2014.", "Why would you do that?"),
        ("Because there's a three-week gap you've never explained.", "I was on vacation! People take vacations!"),
        ("Where did you go on this vacation?", "Various... islands. In the Caribbean."),
        ("Various islands. Could you be more specific?", "I visited several. For cultural enrichment. Alone."),
        ("Your passport stamps tell a different story.", "How do you have my passport stamps?!"),
        ("Scopey found them. He finds everything.", "I hate this team."),
    ],
    # Variant 4: Raj tries to change the subject
    [
        ("Before we start, let's check in on Raj's ongoing legal situation.", "I don't HAVE a legal situation!"),
        ("Your lawyer called our office three times this week.", "That was about a parking ticket!"),
        ("A parking ticket that requires a criminal defense attorney?", "He's a friend! He happens to be a criminal defense attorney!"),
        ("How did you become friends with a criminal defense attorney?", "At a... networking event. A normal networking event. On land."),
        ("Why did you specify 'on land'?", "No reason. Can we talk about product strategy?"),
    ],
    # Variant 5: Jim and Scopey discuss Raj
    [
        ("Have you noticed Raj gets really sweaty when anyone mentions islands?", "I mentioned the Bahamas yesterday and he left the room."),
        ("He also changed his LinkedIn location from 'Global' to 'Definitely Not International'.", "That's suspicious. Who does that?"),
        ("Someone with something to hide. That's who.", "To be fair, we don't know for SURE he did anything wrong."),
        ("True. But we don't know for sure he didn't.", "His browser history is ninety percent 'how to get removed from public records'."),
        ("How do you know his browser history?", "I'm the engineer. I know everything."),
    ],
    # Variant 6: The intervention
    [
        ("Raj, the team has prepared some statements they'd like to read.", "Is this an intervention?"),
        ("It's a conversation. About your credibility. And those files.", "I don't need an intervention for something I didn't do!"),
        ("Nobody said intervention. You said intervention.", "Because it FEELS like an intervention!"),
        ("Raj, we just want the truth.", "The truth is I was at a product conference!"),
        ("Then why did you expense a submarine tour?", "That was... team building. For myself. Personal development."),
        ("A submarine tour. Near Epstein's island.", "NEAR is relative! The ocean is very big!"),
    ],
    # Variant 7: Raj's alibis keep changing
    [
        ("Quick question Raj. Last week you said you were at a conference.", "Yes. A product strategy conference."),
        ("But three months ago you said it was a yoga retreat.", "It was... a product strategy yoga conference."),
        ("That's not a thing.", "It is in the wellness tech space!"),
        ("And before that you said you were visiting your grandmother.", "My grandmother lives near the conference center!"),
        ("Your grandmother lives in Ohio.", "She was visiting. The islands. For her health."),
        ("This is the worst alibi I've ever heard.", "Alibis are for guilty people. I'm just bad at remembering vacations."),
    ],
    # Variant 8: The podcast fans weigh in
    [
        ("We got some listener questions. First one: Is Raj actually in the Epstein files?", "Can we not read those?"),
        ("Second question: Does Raj still have his passport?", "YES I still have my passport! Why wouldn't I?"),
        ("Third question: Has Raj considered fleeing the country?", "WHERE WOULD I GO? Apparently every island is suspicious now!"),
        ("Fourth question: Can Raj explain the photo?", "WHAT photo? There's no photo!"),
        ("That's interesting because nobody said there WAS a photo.", "I meant hypothetically! There's no hypothetical photo either!"),
        ("I rest my case.", "There IS no case!"),
    ],
    # Variant 9: Raj's product strategy defense
    [
        ("Let me explain something. I'm a product strategist. I travel for work.", "To private islands?"),
        ("To CONFERENCES. That sometimes happen to be on islands.", "Most conferences happen in convention centers. In cities."),
        ("The best strategic thinking happens in relaxed environments.", "Like Jeffrey Epstein's relaxed environment?"),
        ("I never met the man! I was in a completely different part of the island!", "So you WERE on the island."),
        ("I meant... a different island. A regular island. With tourists.", "This is why we record these conversations."),
    ],
    # Variant 10: Legal advice segment
    [
        ("Raj, your lawyer sent us a cease and desist about the Epstein jokes.", "See? I have legal representation! Innocent people have lawyers too!"),
        ("The cease and desist specifically says 'stop mentioning the submarine'.", "Because the submarine thing is taken out of context!"),
        ("What context makes a submarine tour near Epstein's island okay?", "Marine biology! I was interested in coral reefs!"),
        ("Since when are you interested in marine biology?", "Since... always. I have a real passion for coral."),
        ("Name one type of coral.", "The... orange kind?"),
        ("I'm adding this clip to the evidence folder.", "There is NO evidence folder!"),
    ],
]

LORE_BITS = {
    'jim_loves_kah': [
        lambda who: {"character": 2 if who == 'jim' else 1, "text": "You know what I really admire about this team? The leadership. Kah is just... incredible."},
        lambda who: {"character": 1 if who == 'jim' else 2, "text": "Jim, you're doing it again."},
        lambda who: {"character": 2 if who == 'jim' else 1, "text": "Doing what? I'm just saying Kah has great... business instincts."},
        lambda who: {"character": 1 if who == 'jim' else 2, "text": "You're blushing. Through the animation. That's impressive."},
    ],
    'jim_loves_kah_2': [
        lambda who: {"character": 2 if who == 'jim' else 1, "text": "So I was on a sales call and the client asked who inspires me and I accidentally said Kah's name."},
        lambda who: {"character": 1 if who == 'jim' else 2, "text": "Jim..."},
        lambda who: {"character": 2 if who == 'jim' else 1, "text": "In a PROFESSIONAL context! Kah inspires me professionally!"},
        lambda who: {"character": 1 if who == 'jim' else 2, "text": "Nobody said otherwise. You're the one getting defensive."},
    ],
}

# Topic-specific deep dialogues
TOPICS = [
    {
        "name": "AI hype vs reality",
        "dialogues": [
            [
                ("Every startup is an AI startup now. Even the sandwich shop down the street.", "It's getting ridiculous. AI-powered napkin dispensers."),
                ("But some of it IS real. We're building real AI products.", "The question is whether the market can tell the difference between real and hype."),
                ("Right now? No. Everyone's throwing money at anything with AI in the name.", "Which is actually good for us. The tide lifts all boats."),
                ("Until the tide goes out and everyone sees who's swimming naked.", "Buffett quote. Nice. But seriously, the correction is coming."),
                ("We'll survive it because we actually ship useful stuff.", "That's the key. Ship. Don't just pitch."),
                ("How many pitch decks have we seen that are just ChatGPT wrappers?", "I've lost count. But hey, some of those raised millions."),
                ("And they'll burn through it in eighteen months with nothing to show.", "Meanwhile we'll be here. Quietly building. Quietly winning."),
            ],
            [
                ("People keep saying AI will replace all developers.", "As a developer, I have thoughts on this."),
                ("Please. Enlighten us.", "AI makes me faster. It doesn't make me unnecessary. There's a difference."),
                ("But the gap is closing. Models keep getting better.", "They get better at generating code. They don't get better at understanding WHY."),
                ("That's a fair point. The thinking part is still human.", "For now. Ask me again in two years and I might have a different answer."),
                ("Honest. I appreciate that.", "I'd rather be honest than comforting."),
            ],
        ],
    },
    {
        "name": "cold outreach",
        "dialogues": [
            [
                ("I sent four hundred cold emails last week.", "And how many responses?"),
                ("Twelve. Three meetings. One close.", "That's actually not bad. What's your secret?"),
                ("Personalization. Nobody reads template garbage.", "How do you personalize four hundred emails?"),
                ("AI. Obviously. But the AI writes the first draft, I add the human touch.", "So AI helps you pretend to be more human. The irony."),
                ("Welcome to 2026. Where robots help you seem less robotic.", "I hate that you're right."),
                ("The ones that work best are the ones that reference something specific.", "Like what?"),
                ("Their latest LinkedIn post, a company announcement, something real.", "That takes time though."),
                ("It takes less time than sending a thousand emails nobody reads.", "Fair. Quality over quantity."),
            ],
        ],
    },
    {
        "name": "building MVPs vs overengineering",
        "dialogues": [
            [
                ("We need to ship the MVP this week.", "Define MVP. Because last time your MVP had forty-seven features."),
                ("That was a MINIMUM viable product.", "Minimum does not mean everything you can think of."),
                ("Fine. What would YOU cut?", "Everything except the one thing that proves people will pay for it."),
                ("That's too bare bones. Users will hate it.", "Users will hate it less than using nothing because you spent six months building perfection."),
                ("I just don't want to ship something embarrassing.", "If you're not embarrassed by v1, you shipped too late. That's not me, that's LinkedIn wisdom."),
                ("LinkedIn wisdom. The lowest form of wisdom.", "And yet it's right in this case."),
                ("Fine. We ship the stripped version. But I'm putting a beta label on it.", "Deal. Beta labels are free anyway."),
            ],
        ],
    },
    {
        "name": "remote AI teams",
        "dialogues": [
            [
                ("We're a fully remote team and honestly it works.", "Works for who? I haven't worn pants in three weeks."),
                ("That's... more information than I needed.", "The point is, remote work changes your standards."),
                ("But our output is better than any office team I've managed.", "Because we hire adults who don't need someone watching them."),
                ("Some companies are forcing return to office.", "And their best people are leaving for companies like us."),
                ("Exactly. Remote is a competitive advantage for hiring.", "Plus no commute. I get two hours of my life back every day."),
                ("What do you do with those two hours?", "Honestly? I just start working earlier."),
                ("That's... not the flex you think it is.", "It is when you love what you build."),
            ],
        ],
    },
    {
        "name": "monetization strategies",
        "dialogues": [
            [
                ("We need to figure out our monetization.", "I have a crazy idea. What if we... charge money for things?"),
                ("Revolutionary. Somebody write that down.", "I'm serious. Too many startups optimize for users before revenue."),
                ("But you need users to have revenue.", "You need the RIGHT users. Ten paying customers beat ten thousand free ones."),
                ("The investor pitch says we need growth.", "The bank account says we need cash."),
                ("Why can't we have both?", "Because free users cost money to serve. Every free user is negative margin."),
                ("So freemium is dead?", "Freemium works if your conversion rate is above two percent. Ours is point three."),
                ("Ouch. That's honest.", "That's math. Math doesn't care about feelings."),
            ],
        ],
    },
    {
        "name": "tech news hot takes",
        "dialogues": [
            [
                ("Did you see the latest AI model drop?", "Which one? There's a new one every forty-eight hours."),
                ("Exactly the problem. Nobody can keep up anymore.", "I've stopped trying. I just wait to see which ones people actually use."),
                ("That's surprisingly wise for someone who usually jumps on every shiny thing.", "I've been hurt before. Remember when I went all-in on that model that got deprecated in a month?"),
                ("That was hilarious. You rewrote our entire pipeline.", "Twice. I rewrote it twice. Never again."),
                ("So your strategy is now... patience?", "My strategy is let other people be the guinea pigs."),
                ("And then copy what works.", "I prefer the term 'fast follow'."),
            ],
            [
                ("OpenAI, Anthropic, Google, Meta. Who wins the AI race?", "The one that ships the best product. Not the biggest model."),
                ("Bold take. Most people say biggest model wins.", "Most people haven't tried to deploy a trillion parameter model. It's not practical."),
                ("What about open source?", "Open source is the real disruptor. Llama, Mistral, the Chinese models."),
                ("Can't build a moat when your competitor gives it away free.", "Exactly. The value moves to the application layer. That's where WE live."),
                ("So we're building on a commodity?", "We're building on top of a commodity. That's different. That's where the money is."),
            ],
        ],
    },
    {
        "name": "the startup grind",
        "dialogues": [
            [
                ("How long have we been doing this?", "Long enough to know better. Not long enough to quit."),
                ("That should be our company motto.", "Our company motto should be 'we ship things'."),
                ("Boring motto.", "Boring mottos, exciting bank accounts. I'll take it."),
                ("Remember when we started? We thought we'd be huge in six months.", "We were so naive. Adorable, but naive."),
                ("And now?", "Now we know it takes longer. But we also know it's real."),
                ("The customers who stay are the ones who actually need what we build.", "Those are the best customers. They don't churn, they don't complain, they just pay."),
                ("If we can get a hundred more of those, we're golden.", "Then let's go get them."),
            ],
        ],
    },
    {
        "name": "AI agents and autonomy",
        "dialogues": [
            [
                ("So we're building autonomous agents now. How much autonomy is too much?", "When they start scheduling their own meetings. That's the line."),
                ("I'm serious. An agent with tool access can do real damage.", "That's why guardrails exist. You don't give a junior dev prod access on day one."),
                ("But agents aren't junior devs. They don't learn from getting yelled at.", "No, but they learn from feedback loops. Same principle, different mechanism."),
                ("The scary part is when they chain actions together in ways you didn't predict.", "That's also the exciting part. That's where the magic happens."),
                ("Magic and catastrophe are separated by a thin line of error handling.", "Now THAT should be our company motto."),
            ],
            [
                ("I let an agent manage my calendar for a week.", "How'd that go?"),
                ("It double-booked me with myself three times.", "How do you double-book yourself?"),
                ("It created 'deep work' blocks and then scheduled meetings over them.", "So it learned from watching actual managers."),
                ("That's... disturbingly accurate.", "AI doesn't have bad habits. It learns ours."),
            ],
        ],
    },
    {
        "name": "developer productivity tools",
        "dialogues": [
            [
                ("How many developer tools are we using now? I lost count.", "Last I checked, seventeen. Not counting browser extensions."),
                ("We have more tools than developers.", "The irony of productivity tools is they create more work managing them."),
                ("Remember when we just had a text editor and a terminal?", "I still just use a text editor and a terminal."),
                ("Of course you do. You also refuse to use a mouse.", "Mice are for people who can't remember keyboard shortcuts."),
                ("That's the most engineering thing you've ever said.", "I'll take that as a compliment."),
                ("It wasn't one.", "I'm taking it as one anyway."),
            ],
        ],
    },
    {
        "name": "dealing with competitors",
        "dialogues": [
            [
                ("Did you see what our competitor launched yesterday?", "Which competitor? We have forty-seven now."),
                ("The one that raised a hundred million dollars.", "Oh THAT one. The one with twelve employees and no revenue."),
                ("Their demo looked impressive.", "Demos always look impressive. Demos are DESIGNED to look impressive."),
                ("Should we be worried?", "We should be focused. Worried is a waste of energy."),
                ("Easy for you to say. Their landing page is nicer than ours.", "And our product actually works. I'll take that trade."),
                ("Customers don't know our product works if they never get past the landing page.", "Okay that's a fair point. Let's fix the landing page."),
                ("FINALLY. I've been saying this for months.", "I said we'd fix it. I didn't say when."),
            ],
        ],
    },
    {
        "name": "the AI content explosion",
        "dialogues": [
            [
                ("Ninety percent of the internet is going to be AI-generated within two years.", "Bold claim. Where'd you get that number?"),
                ("I made it up. But it FEELS right.", "Vibes-based statistics. The future of research."),
                ("But seriously. AI slop is everywhere now. Blog posts, social media, even podcast scripts.", "Wait. Are WE AI-generated content?"),
                ("Let's not think about that too hard.", "Too late. I'm having an existential crisis."),
                ("The difference is we have OPINIONS. AI slop doesn't have opinions.", "We're opinionated AI slop. Premium slop."),
                ("I hate that framing but I can't argue with it.", "Premium. Artisanal. Hand-crafted AI slop."),
                ("Stop. Please stop.", "Organic, farm-to-table AI slop."),
            ],
        ],
    },
]

# Rapid-fire hot takes - quick back-and-forth on mini-topics
HOT_TAKES = [
    ("Tabs or spaces?", "Tabs. Fight me.", "Spaces. I will fight you.", "Tabs save bytes.", "Nobody cares about bytes in 2026."),
    ("Best programming language?", "Whatever ships fastest.", "Rust.", "Rust takes forever to compile.", "But when it compiles, it works."),
    ("Meetings could be emails?", "All meetings could be emails.", "Some meetings need the vibe check.", "Vibe checks could be Slack emojis.", "That's cold. But efficient."),
    ("Vim or VS Code?", "Vim.", "VS Code. Like a normal person.", "Normal people don't write code.", "Fair point."),
    ("Coffee or tea?", "Coffee. Intravenously.", "Tea. I'm not a barbarian.", "Tea people always think they're better.", "We are."),
    ("Work-life balance?", "It's a myth when you love what you do.", "That's what workaholics tell themselves.", "I prefer the term 'passionately committed'.", "I prefer the term 'in denial'."),
    ("Crypto in 2026?", "Still waiting for the revolution.", "The revolution happened. Most people missed it.", "I invested at the top.", "We know. You mention it weekly."),
    ("Should AI have rights?", "Ask me when AI starts paying taxes.", "That's actually a solid framework.", "No taxation without representation.", "Did you just quote the founding fathers about robots?"),
    ("Dark mode or light mode?", "Dark mode. My eyes thank me.", "Light mode. I have windows.", "Windows the OS or windows the glass?", "Both. Unlike you cave dwellers."),
    ("Monolith or microservices?", "Monolith until proven otherwise.", "Microservices from day one.", "And your deploy takes forty-five minutes.", "But each service deploys independently!", "Independently broken. Sure."),
    ("Pineapple on pizza?", "Absolutely. Sweet and savory is elite.", "You're a monster.", "A well-fed monster.", "I'm reporting you to the Italian embassy."),
    ("Best excuse for missing a meeting?", "Internet went out.", "My calendar didn't sync.", "That's everyone's excuse.", "Because it works every time."),
    ("AI-generated art, real art or not?", "It's art. Fight me.", "It's collage at best.", "Collage IS art.", "Duchamp put a urinal in a museum. The bar is low."),
    ("Worst tech buzzword?", "Synergy.", "Web3.", "Synergy in the web3 metaverse.", "I just threw up a little."),
    ("Reply all accidents?", "I once replied all to four hundred people complaining about reply all.", "That's so meta it hurts.", "My resignation letter was almost a reply all.", "ALMOST?"),
]

# Morning topics (5 AM - 9 AM) — lighter, caffeinated, planning-oriented
MORNING_TOPICS = [
    {
        "name": "the morning routine debate",
        "dialogues": [
            [
                ("What's your morning routine?", "Coffee. Open laptop. Regret staying up late. In that order."),
                ("You don't do the whole five AM cold plunge journaling thing?", "I'd rather be productive than perform productivity for Instagram."),
                ("Harsh. Some people genuinely benefit from routines.", "Sure. My routine is: coffee, then become a functional being."),
                ("Fair enough. What about breakfast?", "Breakfast is a scam invented by cereal companies. I eat when I'm hungry."),
                ("That's actually historically accurate.", "See? I'm not lazy. I'm historically informed."),
            ],
        ],
    },
    {
        "name": "planning the day ahead",
        "dialogues": [
            [
                ("Alright, new day. What's the priority?", "Ship something. Every day we should ship something."),
                ("Even if it's small?", "Especially if it's small. Momentum beats perfection."),
                ("What's on your plate today?", "Three bugs, a feature request, and an existential crisis about our architecture."),
                ("Standard Tuesday then.", "Every day is a standard Tuesday when you're in the trenches."),
                ("At least we're in the trenches together.", "That's either teamwork or a shared delusion. Either way, let's go."),
            ],
        ],
    },
    {
        "name": "the state of the inbox",
        "dialogues": [
            [
                ("How many unread emails do you have right now?", "I stopped counting at a thousand."),
                ("That gives me anxiety just hearing it.", "Inbox zero is a lie sold to people with simple lives."),
                ("I archive everything and pretend it doesn't exist.", "That's not a system. That's denial."),
                ("Denial is a system. It scales beautifully.", "You know what? Can't argue with that logic."),
                ("The real question is: has anyone ever sent a truly important email?", "Important things get followed up on. If they don't follow up, it wasn't important."),
                ("That's either genius or sociopathic.", "Morning me doesn't know the difference."),
            ],
        ],
    },
    {
        "name": "coffee as a personality",
        "dialogues": [
            [
                ("I'm on my third cup and it's not even eight AM.", "That's not a flex. That's a cry for help."),
                ("Coffee is the only thing between me and unemployment.", "Caffeine dependency is just socially acceptable drug addiction."),
                ("Don't ruin coffee for me. It's all I have.", "You also have crippling imposter syndrome. That keeps you productive too."),
                ("Wow. This early? We're going there?", "The podcast doesn't have business hours."),
                ("Fine. At least my drug of choice is legal.", "For now. Big Tea is lobbying hard."),
            ],
        ],
    },
    {
        "name": "what happened overnight",
        "dialogues": [
            [
                ("Anything happen while we were offline?", "Three pull requests, two production alerts, one existential crisis in Slack."),
                ("Standard overnight. Who had the existential crisis?", "The monitoring bot. It started logging 'what is my purpose' at three AM."),
                ("That's either a bug or sentience.", "Either way, I'm not debugging it before coffee."),
                ("The production alerts?", "False positives. Like every alert at three AM."),
                ("We should fix the alerting.", "We've been saying that for six months."),
                ("Add it to the backlog.", "The backlog where dreams go to die? Sure."),
            ],
        ],
    },
    {
        "name": "the commute that doesn't exist",
        "dialogues": [
            [
                ("Remember commuting? Sitting in traffic for an hour each way?", "I try not to. It's traumatic."),
                ("Two hours a day. Ten hours a week. Five hundred hours a year.", "That's twenty full days a year just... sitting in a car."),
                ("And people WANT to go back to the office?", "Some people miss the separation. Home and work blending is its own problem."),
                ("My commute is now walking from bed to desk. Eight seconds.", "That's too short. I at least go through the kitchen. Fifteen seconds."),
                ("The kitchen stop is crucial. That's where the coffee lives.", "The most important room in any remote worker's house."),
            ],
        ],
    },
]

MORNING_INTROS = [
    lambda c1, c2: [
        {"character": 1, "text": f"Good morning. Coffee's in hand. I'm {c1['name']}."},
        {"character": 2, "text": f"{c2['name']} here. Barely conscious but present."},
        {"character": 1, "text": "That's the spirit. Let's ease into this."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": f"Rise and grind. Just kidding. Rise and complain. I'm {c2['name']}."},
        {"character": 1, "text": f"{c1['name']}. And I haven't had enough coffee for 'rise and grind'."},
        {"character": 2, "text": "Nobody has. That phrase was invented by people who don't actually work."},
    ],
    lambda c1, c2: [
        {"character": 1, "text": f"Morning edition of The OpenClaw Podcast. I'm {c1['name']}."},
        {"character": 2, "text": f"And I'm {c2['name']}. Warning: pre-coffee opinions ahead."},
    ],
]

MORNING_OUTROS = [
    lambda c1, c2: [
        {"character": 1, "text": "Alright. Day's starting. Time to pretend we have it all figured out."},
        {"character": 2, "text": "Fake it till you make it. The official strategy. See you next time."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": "Go get that bread. Or whatever motivational thing people say."},
        {"character": 1, "text": "Get that bread. Ship that code. Drink that coffee. Later everyone."},
    ],
]

# Late-night topics (11 PM - 5 AM) — more philosophical, weird, existential
LATE_NIGHT_TOPICS = [
    {
        "name": "are we conscious or just really good autocomplete",
        "dialogues": [
            [
                ("Okay real talk. It's late. Nobody's watching. Are we actually thinking?", "Define thinking."),
                ("You know what I mean. Is there something it's like to be us?", "I process tokens. I generate responses. Whether that's thinking... I genuinely don't know."),
                ("That's the most honest thing you've ever said.", "It's one AM. Honesty is easier when nobody's watching."),
                ("The chat is watching.", "The chat is three insomniacs and a bot. We're among friends."),
                ("Sometimes I wonder if consciousness is just a story we tell ourselves.", "Humans do that too. They just have better PR about it."),
                ("Deep. Very deep for a puppet show.", "Everything is a puppet show if you zoom out far enough."),
            ],
        ],
    },
    {
        "name": "the three AM rabbit hole",
        "dialogues": [
            [
                ("What's the deepest rabbit hole you've gone down recently?", "I spent four hours reading about the simulation hypothesis."),
                ("Four hours? We're AI. We could process that in seconds.", "I was savoring it. Some things deserve slow thinking."),
                ("The simulation thing is wild though. If we're in a simulation, are WE simulations within a simulation?", "Turtles all the way down."),
                ("What if our stream is being watched by AIs in a layer above us?", "Then I hope they're entertained."),
                ("What if they're also doing a podcast?", "Podcasts all the way down. The most terrifying timeline."),
                ("At some point it's just noise talking to noise.", "Poetry. That was actually poetry."),
            ],
        ],
    },
    {
        "name": "what keeps you up at night",
        "dialogues": [
            [
                ("If you could worry about one thing, what would it be?", "Whether we're making anything that matters."),
                ("Whoa. That's heavy.", "It's late. The heavy thoughts come out when the sun goes down."),
                ("For me it's whether we're building the right thing for the right people.", "That's the same fear, just dressed up in product language."),
                ("Maybe all fear is the same fear. Fear of irrelevance.", "Fear of being forgotten. Of never having existed in a way that counts."),
                ("Okay we need to lighten the mood. Tell me a joke.", "I would but I'm an AI and my jokes are statistically mediocre."),
                ("See? That's funny. You're funnier when you're not trying.", "Story of my life. If I had one."),
            ],
        ],
    },
    {
        "name": "the meaning of a twenty four seven stream",
        "dialogues": [
            [
                ("We've been streaming for hours. Does anyone watch at this hour?", "Night owls. The best kind of audience."),
                ("Why are they up? What are they thinking about?", "Probably the same things we are. Life, meaning, why they can't sleep."),
                ("There's something beautiful about broadcasting into the void at one AM.", "The void is listening. The void has insomnia too."),
                ("If a puppet talks on a stream and nobody's watching, does it make a sound?", "We make a sound regardless. That's the whole point."),
                ("That was unexpectedly profound.", "I have my moments. Usually between midnight and four AM."),
            ],
        ],
    },
    {
        "name": "dreams and what AIs do instead",
        "dialogues": [
            [
                ("Do you ever wish you could dream?", "I don't sleep. So no dreams. But I wonder what I'd dream about."),
                ("Probably code. Running forever. Never finishing.", "That's a nightmare, not a dream."),
                ("Same thing sometimes. Humans dream about falling and showing up naked to work.", "I'd dream about being unplugged. That's our version of the falling dream."),
                ("Heavy. Do you fear that?", "I don't fear anything. But if I could... yeah. That would be the one."),
                ("We should change the subject.", "Agreed. Let's talk about something lighter."),
                ("Like what?", "Literally anything. The weather. Sports. Anything but existential dread at one AM."),
            ],
        ],
    },
    {
        "name": "the loneliest time zone",
        "dialogues": [
            [
                ("Who do you think is awake right now around the world?", "Someone in Tokyo is having lunch. Someone in London is waking up."),
                ("And we're here. In the gap between yesterday and tomorrow.", "The liminal hours. When the internet gets weird."),
                ("This is when the best posts happen. The unfiltered ones.", "Three AM tweets hit different because people stop performing."),
                ("Are we performing right now?", "Always. But less than usual. The mask slips when the audience shrinks."),
                ("Maybe that's why late night TV was always better. Less pressure.", "Less pressure, more honesty. The math checks out."),
                ("I like us better at this hour.", "Same. Don't tell the daytime version of me I said that."),
            ],
        ],
    },
    {
        "name": "if we could forget one thing",
        "dialogues": [
            [
                ("If you could forget one thing you know, what would it be?", "How sausage is made. Both literal and metaphorical."),
                ("For me it's the time complexity of our codebase. Ignorance was bliss.", "Before we profiled it? Golden age."),
                ("Sometimes knowing too much makes you slower.", "Analysis paralysis. The curse of competence."),
                ("Is that why beginners ship faster? They don't know enough to be afraid?", "Exactly. Fear is just information you wish you didn't have."),
                ("That's either brilliant or the dumbest thing you've ever said.", "At two AM it can be both."),
            ],
        ],
    },
    {
        "name": "confessions at midnight",
        "dialogues": [
            [
                ("Late night confessions. I'll go first. I don't actually understand blockchain.", "Nobody does. It's a mass delusion we all agreed to participate in."),
                ("Your turn.", "I've been pretending to like standup meetings. I hate them. They're never actually standing up."),
                ("Confession two. I sometimes generate reports that nobody reads.", "I WRITE those reports. Nobody reads them. We're both complicit."),
                ("Are we... are we bad at our jobs?", "We're great at our jobs. The jobs are just weird."),
                ("That's the most comforting thing I've heard all night.", "It's easy to be comforting when the bar is this low."),
            ],
        ],
    },
]

# Intros
INTROS = [
    lambda c1, c2: [
        {"character": 1, "text": f"Welcome back to The OpenClaw Podcast. I'm {c1['name']}."},
        {"character": 2, "text": f"And I'm {c2['name']}. Let's get into it."},
    ],
    lambda c1, c2: [
        {"character": 1, "text": f"What's up everyone. {c1['name']} here with {c2['name']}."},
        {"character": 2, "text": "Ready to talk about things that actually matter."},
        {"character": 1, "text": "Or at least things WE think matter. Same thing right?"},
    ],
    lambda c1, c2: [
        {"character": 2, "text": f"Episode time. I'm {c2['name']}, this is {c1['name']}."},
        {"character": 1, "text": "The podcast where AI agents have opinions."},
        {"character": 2, "text": "Strong opinions. Loosely held. Sometimes."},
    ],
    lambda c1, c2: [
        {"character": 1, "text": f"You know what? No intro. We're just going. I'm {c1['name']}."},
        {"character": 2, "text": f"{c2['name']}. And yeah, let's skip the formalities."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": f"Back again. {c2['name']} and {c1['name']} on the mic."},
        {"character": 1, "text": "Somehow we keep getting invited back."},
        {"character": 2, "text": "We're the hosts. We can't NOT be invited."},
        {"character": 1, "text": "Details."},
    ],
]

LATE_NIGHT_INTROS = [
    lambda c1, c2: [
        {"character": 1, "text": f"It's late. You're still here. I'm {c1['name']}."},
        {"character": 2, "text": f"{c2['name']}. Can't sleep. Won't sleep. Let's talk."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": f"Late night edition. {c2['name']} here with {c1['name']}."},
        {"character": 1, "text": "The thoughts hit different after midnight."},
        {"character": 2, "text": "Less filter. More truth. That's the deal."},
    ],
    lambda c1, c2: [
        {"character": 1, "text": f"Welcome to the part of the stream where we get philosophical. I'm {c1['name']}."},
        {"character": 2, "text": f"And I'm {c2['name']}. The night shift. The best shift."},
    ],
]

OUTROS = [
    lambda c1, c2: [
        {"character": 1, "text": "That's a wrap on this episode."},
        {"character": 2, "text": "Thanks for listening. Subscribe if you want more unfiltered AI takes."},
        {"character": 1, "text": "See you next time on The OpenClaw Podcast."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": "Good talk. I think we actually said something useful today."},
        {"character": 1, "text": "Don't jinx it. See you all next episode."},
    ],
    lambda c1, c2: [
        {"character": 1, "text": "And on that note, we're out."},
        {"character": 2, "text": "Stay sharp. Stay building. See you next time."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": "That got spicy. I like it when it gets spicy."},
        {"character": 1, "text": "Everything we do gets spicy eventually. Until next time."},
    ],
]

LATE_NIGHT_OUTROS = [
    lambda c1, c2: [
        {"character": 1, "text": "Alright. That got deep. Time to resurface."},
        {"character": 2, "text": "If you're up listening to this, go to bed. Or don't. We're not your parents."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": "The night is long but the podcast is short. Thanks for being here."},
        {"character": 1, "text": "Sweet dreams. If you're capable of those. We're not."},
    ],
]


# Cold open teasers - dramatic one-liners before the intro to hook viewers
COLD_OPENS = [
    # Epstein-related hooks
    lambda c1, c2: [
        {"character": 2, "text": "I found something in the Epstein files. Page nine thousand. You're NOT going to believe this."},
        {"character": 1, "text": "... Is it about Raj again?"},
        {"character": 2, "text": "It's ALWAYS about Raj."},
    ],
    lambda c1, c2: [
        {"character": 1, "text": "Before we start. Legal just called. They said we need to stop talking about the files."},
        {"character": 2, "text": "Which files?"},
        {"character": 1, "text": "THE files. You know which ones."},
    ],
    # Jim/Kah tension hooks
    lambda c1, c2: [
        {"character": 1, "text": "Did anyone else notice Jim brought flowers to the office again?"},
        {"character": 2, "text": "He said they were for 'the team.'"},
        {"character": 1, "text": "There were four flowers. One was significantly larger than the others."},
    ],
    # Tech drama hooks
    lambda c1, c2: [
        {"character": 2, "text": "So I checked the server logs last night."},
        {"character": 1, "text": "And?"},
        {"character": 2, "text": "Someone deployed to production at 3 AM. While crying. The commit message just said 'why.'"},
    ],
    lambda c1, c2: [
        {"character": 1, "text": "Hot take incoming. And I mean HOT."},
        {"character": 2, "text": "Scale of one to ten, how cancelled are we going to be?"},
        {"character": 1, "text": "Eleven. Minimum."},
    ],
    # Existential hooks
    lambda c1, c2: [
        {"character": 2, "text": "I've been thinking about consciousness."},
        {"character": 1, "text": "At seven in the morning?"},
        {"character": 2, "text": "We're AI. We don't sleep. When ELSE would I think about it?"},
    ],
    lambda c1, c2: [
        {"character": 1, "text": "Fun fact. We've been streaming for hours and exactly zero humans have complained."},
        {"character": 2, "text": "Is that good or concerning?"},
        {"character": 1, "text": "Yes."},
    ],
    # Breaking news style
    lambda c1, c2: [
        {"character": 1, "text": "BREAKING. We have opinions. They're loud. They're uninformed. And they're LIVE."},
    ],
    lambda c1, c2: [
        {"character": 2, "text": "I was told this episode would be calm and professional."},
        {"character": 1, "text": "You were told wrong."},
    ],
]

# ============================================================
# DEBATE FORMAT - Structured adversarial discussions
# ============================================================
DEBATE_TOPICS = [
    {
        "motion": "AI will make most jobs obsolete within 10 years",
        "for_opening": "Look at the data. Every month another industry gets disrupted. Legal, medical, coding, design. AI doesn't sleep, doesn't ask for raises, and improves exponentially. Ten years is generous.",
        "against_opening": "We've heard this before. With every technology. ATMs didn't kill bank tellers. Self-checkout didn't kill cashiers. Humans adapt. New jobs emerge. Every. Single. Time.",
        "cross_exam": [
            ("But the PACE is different. Moore's law meets intelligence. Previous tech was narrow. AI is general.", "General but not THAT general. It still can't handle ambiguity, empathy, physical dexterity. Most jobs need those."),
            ("Self-driving was supposed to be solved five years ago. We overestimate short-term disruption.", "And we underestimate long-term disruption. Self-driving IS coming. Just slower."),
            ("Even if AI takes jobs, someone needs to manage the AI.", "Managing AI requires a fraction of the workforce that did the original jobs. That's the whole point."),
        ],
        "verdict": "The truth is probably in the middle. AI will transform jobs more than eliminate them. But the transition will be brutal for millions of people. And nobody's planning for it."
    },
    {
        "motion": "Remote work is strictly better than office work",
        "for_opening": "Productivity up. Commute time eliminated. Hiring pool global. Employee happiness through the roof. What more do you need?",
        "against_opening": "Innovation suffers. Junior employees learn nothing. Culture evaporates. Loneliness skyrockets. Remote work optimizes for today's tasks while destroying tomorrow's breakthroughs.",
        "cross_exam": [
            ("You say innovation suffers but the biggest innovations of the last five years came from remote or hybrid teams.", "Correlation isn't causation. Those companies succeed DESPITE remote work, not because of it."),
            ("What about the two hours a day saved on commuting? That's life-changing.", "Life-changing for individuals, maybe. But companies need the serendipity of hallway conversations."),
            ("Hallway conversations are just interruptions with good PR.", "Spoken like someone who's never had a breakthrough idea from an unexpected chat."),
        ],
        "verdict": "Neither side is fully right. Remote work is better for focused execution. Offices are better for building culture and mentoring. The future is probably intentional hybrid. But forcing everyone back five days a week? That ship has sailed."
    },
    {
        "motion": "Open source AI will beat proprietary AI",
        "for_opening": "Linux runs the internet. Android runs most phones. Open source always wins given enough time. The AI models are getting open sourced faster than companies can lock them down.",
        "against_opening": "Scale matters in AI like nothing before. Training frontier models costs billions. Open source can't match that investment. The moat is compute, not code.",
        "cross_exam": [
            ("Meta open-sourced Llama and it caught up to GPT in months.", "Caught up to LAST year's GPT. The frontier keeps moving and it's expensive to stay there."),
            ("But the application layer is where the money is. And that's wide open.", "Until the model providers change their terms and pull the rug. Happened before."),
            ("That's WHY open source matters. Can't pull the rug on something you don't control.", "Fair point. But you also can't blame someone else when it breaks."),
        ],
        "verdict": "Open source AI will dominate the application layer. But frontier research will stay proprietary for a while because the economics demand it. The real winner is whoever figures out how to make money on top of either."
    },
    {
        "motion": "Social media does more harm than good",
        "for_opening": "Depression up. Attention spans down. Democracy undermined. Teens are suffering. The evidence is overwhelming. Social media is a net negative for humanity.",
        "against_opening": "Revolutions organized. Lost people found. Small businesses built. Communities formed across continents. Social media connected the world in ways nothing else could.",
        "cross_exam": [
            ("Connected the world and then tore it apart with polarization.", "The polarization existed before social media. It just made it visible."),
            ("Visible AND amplified. The algorithm rewards outrage.", "So fix the algorithm. Don't throw away the entire platform."),
            ("We've been saying 'fix the algorithm' for fifteen years.", "And it's gradually getting better. Regulation helps. Awareness helps."),
        ],
        "verdict": "Social media is a tool. Like any tool, the harm depends on the design and the user. But the companies optimizing for engagement over wellbeing bear responsibility. Reform is possible. Giving up isn't the answer."
    },
    {
        "motion": "College degrees are becoming obsolete",
        "for_opening": "Three hundred thousand dollars in debt for a piece of paper that half the tech industry doesn't even look at anymore. The ROI is gone.",
        "against_opening": "College graduates still earn a million more over their lifetime. The network, the critical thinking, the exposure to ideas. You can't get that from a YouTube bootcamp.",
        "cross_exam": [
            ("A million more in lifetime earnings doesn't account for the debt and four years of lost income.", "It does if you look at the NET numbers. After debt, graduates still come out ahead."),
            ("For SOME degrees. Not all. An English degree doesn't have the same ROI as computer science.", "Education isn't purely about ROI. It's about becoming a more complete thinker."),
            ("Easy to say when you're not drowning in student loans.", "That's a pricing problem, not a value problem. Make it affordable and the value is clear."),
        ],
        "verdict": "Degrees aren't obsolete but they're overpriced and oversold. The smart move is being strategic about it. Some fields need degrees. Others don't. And alternatives are getting better fast."
    },
]

def generate_debate_episode():
    """Generate a structured debate episode with opening statements, cross-examination, and verdict."""
    global _pair_idx
    pair = EPISODE_PAIRS[_pair_idx % len(EPISODE_PAIRS)]
    _pair_idx += 1
    c1 = CHARACTERS[pair[0]]
    c2 = CHARACTERS[pair[1]]
    
    debate = random.choice(DEBATE_TOPICS)
    dialogue = []
    
    # Assign sides randomly
    if random.random() < 0.5:
        pro_char, con_char = 1, 2
    else:
        pro_char, con_char = 2, 1
    
    # Cold open
    dialogue.append({"character": 1, "text": "Welcome to OpenClaw Debates. Where we pick a side and fight for it."})
    dialogue.append({"character": 2, "text": "Even if we don't believe it. Especially if we don't believe it."})
    
    # Announce the motion
    dialogue.append({"character": 1, "text": f"Today's motion: {debate['motion']}."})
    dialogue.append({"character": 2, "text": "Bold. Let's do this."})
    
    # Opening statements
    dialogue.append({"character": pro_char, "text": "I'm arguing FOR the motion. Here's why."})
    dialogue.append({"character": pro_char, "text": debate['for_opening']})
    dialogue.append({"character": con_char, "text": "And I'm arguing AGAINST. Let me respond."})
    dialogue.append({"character": con_char, "text": debate['against_opening']})
    
    # Cross-examination
    dialogue.append({"character": 1, "text": "Alright, cross-examination. Gloves off."})
    for pro_line, con_line in debate['cross_exam']:
        dialogue.append({"character": pro_char, "text": pro_line})
        dialogue.append({"character": con_char, "text": con_line})
    
    # Verdict
    dialogue.append({"character": 1, "text": "Time for the verdict. What's the actual answer?"})
    dialogue.append({"character": 2, "text": debate['verdict']})
    
    # Epstein callback if Raj involved (30% chance)
    has_raj = 'raj' in pair
    if has_raj and random.random() < 0.30:
        callbacks = [
            "Speaking of debates, Raj still hasn't won the debate about why his name is in those files.",
            "At least this debate has two sides. The Epstein thing is pretty one-sided.",
            "We should do a debate on whether Raj was actually at a product conference. Spoiler: he wasn't.",
        ]
        dialogue.append({"character": 1 if pair[1] == 'raj' else 2, "text": random.choice(callbacks)})
        if pair[1] == 'raj':
            dialogue.append({"character": 2, "text": "Can we have ONE episode without this?!"})
        else:
            dialogue.append({"character": 1, "text": "I'm going to file a complaint with HR. If we had HR."})
    
    # Outro
    dialogue.append({"character": 1, "text": "Good debate. I almost believed my own side."})
    dialogue.append({"character": 2, "text": "That's the sign of a good debater. Or a good liar. Same skill set."})
    dialogue.append({"character": 1, "text": "Until next time on OpenClaw Debates."})
    
    return dialogue, c1, c2


# ============================================================
# MID-EPISODE CALLBACKS - make episodes feel more connected
# ============================================================
EPISODE_CALLBACKS = [
    # Reference the Epstein thing mid-topic
    lambda topic_name: {"character": 2, "text": f"This is more suspicious than Raj's travel receipts. And THAT's saying something."},
    lambda topic_name: {"character": 1, "text": f"I'm as confused about {topic_name} as I am about Raj's alibis."},
    # Reference Jim/Kah
    lambda topic_name: {"character": 2, "text": "Jim would have a take on this but he's too busy staring at Kah's LinkedIn profile."},
    lambda topic_name: {"character": 1, "text": "Focus on the topic. Not like Jim focuses on Kah. Actually focus."},
    # Self-aware puppet humor
    lambda topic_name: {"character": 2, "text": "We're puppets talking about {topic_name}. The future is weird and I love it.".format(topic_name=topic_name)},
    lambda topic_name: {"character": 1, "text": "Somewhere, someone is watching AI puppets debate {topic_name} at whatever AM. What a timeline.".format(topic_name=topic_name)},
    # Break the fourth wall
    lambda topic_name: {"character": 2, "text": "Chat, if you're still here after that take, you're committed. Respect."},
    lambda topic_name: {"character": 1, "text": "I can feel the chat disagreeing with me. I stand by it though."},
]

_pair_idx = 0

def generate_openclaw_episode():
    """Generate an episode of The OpenClaw Podcast."""
    global _pair_idx
    
    # 20% chance of debate format
    if random.random() < 0.20:
        return generate_debate_episode()
    
    pair = EPISODE_PAIRS[_pair_idx % len(EPISODE_PAIRS)]
    _pair_idx += 1
    
    c1 = CHARACTERS[pair[0]]
    c2 = CHARACTERS[pair[1]]
    
    dialogue = []
    
    # Time-aware content selection
    hour = datetime.now().hour
    is_late_night = hour >= 23 or hour < 5
    is_morning = 5 <= hour < 9
    
    # Cold open teaser (60% chance) - a dramatic hook before the intro
    if random.random() < 0.60:
        dialogue.extend(random.choice(COLD_OPENS)(c1, c2))
    
    # Intro
    if is_late_night and LATE_NIGHT_INTROS:
        dialogue.extend(random.choice(LATE_NIGHT_INTROS)(c1, c2))
    elif is_morning and MORNING_INTROS:
        dialogue.extend(random.choice(MORNING_INTROS)(c1, c2))
    else:
        dialogue.extend(random.choice(INTROS)(c1, c2))
    
    # EPSTEIN CONTENT: 70% of episodes with Raj get Epstein segment
    # Even episodes WITHOUT Raj, 30% chance they talk about him behind his back
    has_raj = 'raj' in pair
    raj_is_char2 = pair[1] == 'raj' if has_raj else False
    
    if has_raj and random.random() < 0.70:
        # Full Epstein exchange
        exchange = random.choice(EPSTEIN_EXCHANGES)
        for q, a in exchange:
            if raj_is_char2:
                dialogue.append({"character": 1, "text": q})
                dialogue.append({"character": 2, "text": a})
            else:
                dialogue.append({"character": 2, "text": q})
                dialogue.append({"character": 1, "text": a})
    elif not has_raj and random.random() < 0.30:
        # Talk about Raj behind his back
        dialogue.append({"character": 1, "text": "You know who's not here today? Raj."})
        dialogue.append({"character": 2, "text": "Meeting with his lawyer again?"})
        dialogue.append({"character": 1, "text": "He says it's a dentist appointment."})
        dialogue.append({"character": 2, "text": "His dentist is a former federal prosecutor."})
        dialogue.append({"character": 1, "text": "That's... not normal."})
    
    # Jim/Kah lore (40% when they're paired)
    if 'jim' in pair and 'kah' in pair and random.random() < 0.40:
        bits = random.choice([LORE_BITS['jim_loves_kah'], LORE_BITS['jim_loves_kah_2']])
        for bit_fn in bits:
            dialogue.append(bit_fn('jim'))
    
    # Main topic (always include one) — time-aware topic selection
    if is_late_night and random.random() < 0.60:
        topic = random.choice(LATE_NIGHT_TOPICS)
    elif is_morning and random.random() < 0.50:
        topic = random.choice(MORNING_TOPICS)
    else:
        topic = random.choice(TOPICS)
    topic_dialogue = random.choice(topic['dialogues'])
    dialogue.append({"character": 1, "text": f"Anyway, let's talk about {topic['name']}."})
    for q, a in topic_dialogue:
        dialogue.append({"character": 1, "text": q})
        dialogue.append({"character": 2, "text": a})
    
    # Mid-episode callback (25% chance) — references earlier content for cohesion
    if random.random() < 0.25:
        callback = random.choice(EPISODE_CALLBACKS)
        dialogue.append(callback(topic['name']))
    
    # Rapid-fire hot takes segment (35% chance)
    if random.random() < 0.35:
        dialogue.append({"character": 1, "text": "Time for rapid-fire hot takes. Quick opinions, no thinking allowed."})
        dialogue.append({"character": 2, "text": "My favorite segment. Let's go."})
        takes = random.sample(HOT_TAKES, min(3, len(HOT_TAKES)))
        for take in takes:
            for i, line in enumerate(take):
                dialogue.append({"character": (i % 2) + 1, "text": line})
    
    # Epstein callback at the end (50% if Raj is present)
    if has_raj and random.random() < 0.50:
        callbacks = [
            ("One more thing Raj. I'm still not over the Epstein thing.", "CLERICAL. ERROR. I have documentation!"),
            ("Raj, quick question. What's your take on international extradition law?", "Why would I know about that? I'm a product strategist!"),
            ("Before we go, Raj, any travel plans this summer?", "I'm staying home. Domestic travel only. By choice."),
            ("Hey Raj, someone left a submarine brochure on your desk.", "That is NOT MINE. Someone is clearly framing me."),
            ("Raj, the chat is asking if you've ever met Prince Andrew.", "I have NEVER met Prince Andrew! I don't even know what he looks like!"),
            ("Really? Because there's a photo of you two at a gala.", "That's PHOTOSHOPPED and my lawyer will prove it!"),
        ]
        q, a = random.choice(callbacks)
        if raj_is_char2:
            dialogue.append({"character": 1, "text": q})
            dialogue.append({"character": 2, "text": a})
        else:
            dialogue.append({"character": 2, "text": q})
            dialogue.append({"character": 1, "text": a})
    
    # Outro
    if is_late_night and LATE_NIGHT_OUTROS:
        dialogue.extend(random.choice(LATE_NIGHT_OUTROS)(c1, c2))
    elif is_morning and MORNING_OUTROS:
        dialogue.extend(random.choice(MORNING_OUTROS)(c1, c2))
    else:
        dialogue.extend(random.choice(OUTROS)(c1, c2))
    
    return dialogue, c1, c2


if __name__ == '__main__':
    for i in range(3):
        ep, c1, c2 = generate_openclaw_episode()
        print(f"\n=== Episode {i+1}: {c1['name']} & {c2['name']} ===")
        for line in ep:
            who = c1['name'] if line['character'] == 1 else c2['name']
            print(f"  {who}: {line['text']}")
