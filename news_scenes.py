"""
News-driven scenes - Hard-hitting current topics for puppet commentary.
Updated with 2026 trends and issues.
"""
import random

# Current hot topics with multi-exchange deep-dive dialogues
CURRENT_TOPICS = [
    # AI & Technology
    {
        "topic": "AI taking jobs",
        "exchanges": [
            ("So AI is now writing code, making art, and even doing legal work.", "Yeah and some people are terrified about it."),
            ("Can you blame them? Imagine training for years and a computer does it in seconds.", "But new technology has always created new jobs too. Cars replaced horses but created mechanics."),
            ("That's true but the pace is different this time. AI learns faster than we can adapt.", "So what's the answer? Do we slow down AI or speed up education?"),
            ("Maybe both? We need to rethink what work even means.", "Universal basic income keeps coming up in these conversations."),
            ("It used to sound radical. Now it sounds practical.", "The real question is who pays for it. The companies making billions from AI?"),
            ("That seems fair. They're profiting from replacing human labor.", "It's going to be the defining debate of our generation. No easy answers."),
        ]
    },
    {
        "topic": "AI bubble and the economy",
        "exchanges": [
            ("Did you see the tech stocks? AI companies are losing billions.", "The bubble is deflating. People are realizing AI can't do everything they promised."),
            ("But the technology IS real. It's just overhyped.", "That's what they said about the dot com bubble. Some survived, most didn't."),
            ("The difference is AI is already integrated everywhere. You can't un-integrate it.", "True but the investment levels are unsustainable. Hundreds of billions with no profit."),
            ("Someone's going to figure out the business model eventually.", "Or a lot of companies are going to go bankrupt trying."),
            ("The workers caught in the middle are the real concern.", "Always are. Tech booms and busts, regular people pay the price."),
        ]
    },
    {
        "topic": "quantum computing breakthrough",
        "exchanges": [
            ("IBM says 2026 is the year quantum computers beat classical ones.", "That's huge. Like, civilization-changing huge."),
            ("It could break encryption, revolutionize medicine, solve climate models.", "Wait, break encryption? That means every password, every bank..."),
            ("That's the terrifying part. The security implications are massive.", "So we're building something that could hack everything?"),
            ("There's quantum-safe encryption being developed too. It's an arms race.", "I just hope the defense stays ahead of the offense."),
            ("History says it usually doesn't. At least not at first.", "Well that's comforting. Thanks for that."),
        ]
    },
    # Social Issues
    {
        "topic": "social media and mental health",
        "exchanges": [
            ("Studies keep showing social media is destroying kids' mental health.", "And yet every kid has a phone glued to their face."),
            ("Parents feel trapped. You can't be the only kid without a phone.", "It's a collective action problem. Everyone has to change at once."),
            ("Some schools are banning phones entirely.", "Good! Kids need to learn to be bored. Boredom creates creativity."),
            ("But the companies designing these apps know exactly what they're doing.", "Addictive by design. Billions spent on keeping eyeballs glued to screens."),
            ("At what point do we treat it like we treat tobacco?", "When enough people get angry enough to demand regulation."),
            ("That's starting to happen. Lawsuits, new laws, parental movements.", "It's about time. A whole generation's wellbeing is at stake."),
        ]
    },
    {
        "topic": "the housing crisis",
        "exchanges": [
            ("Can we talk about housing prices? Because I'm losing my mind.", "The average house costs what, ten times the average salary now?"),
            ("More in some cities. An entire generation locked out of homeownership.", "And rents keep going up too. Where are people supposed to live?"),
            ("Meanwhile corporate investors are buying up neighborhoods.", "Turning homes into investment vehicles instead of places to live."),
            ("Some cities are fighting back. Banning corporate buyers, rent controls.", "But the supply problem is real too. We just don't build enough housing."),
            ("Zoning laws, NIMBYism, construction costs. It's a perfect storm.", "Something has to give. You can't have a functioning society where nobody can afford shelter."),
        ]
    },
    {
        "topic": "loneliness epidemic",
        "exchanges": [
            ("The surgeon general called loneliness a public health epidemic.", "It sounds dramatic but the numbers back it up. People are more isolated than ever."),
            ("Work from home, social media replacing real connection, smaller families.", "And it's literally killing people. Loneliness is as bad as smoking fifteen cigarettes a day."),
            ("That stat always gets me. We're social creatures living antisocial lives.", "Third places are disappearing too. No more hangout spots that aren't about spending money."),
            ("Libraries, parks, community centers. We need more of those.", "But who funds them? Everyone wants lower taxes AND better community spaces."),
            ("It starts with just talking to your neighbors. Small stuff.", "You're right. We can't wait for policy. We have to rebuild connection ourselves."),
        ]
    },
    # Climate & Environment
    {
        "topic": "climate change urgency",
        "exchanges": [
            ("Another record-breaking year for temperatures.", "At this point the records are just depressing. When does it stop?"),
            ("Scientists say we've already locked in significant warming.", "But the difference between two degrees and four degrees is enormous."),
            ("It's the difference between difficult and catastrophic.", "So everything we do still matters. Even if we can't prevent all of it."),
            ("Renewable energy is cheaper than fossil fuels now. That's progress.", "But emissions are still rising. Cheaper doesn't mean fast enough."),
            ("The political will is the bottleneck. The technology exists.", "Always has been. We know what to do. We just won't do it fast enough."),
            ("I refuse to be completely hopeless though.", "Me too. But I'm keeping my eyes wide open about where we're headed."),
        ]
    },
    # Politics & Society
    {
        "topic": "the state of democracy",
        "exchanges": [
            ("Is it just me or does democracy feel fragile right now?", "It's not just you. Authoritarianism is on the rise globally."),
            ("Disinformation, polarization, declining trust in institutions.", "People feel like the system doesn't work for them. And honestly, for many it doesn't."),
            ("But the alternative is worse. We've seen what happens without democracy.", "The problem is people compare imperfect democracy to imaginary perfect alternatives."),
            ("Social media algorithms push people to extremes.", "And politicians exploit that instead of trying to fix it."),
            ("What gives you hope?", "Young people. They're angry, informed, and they're not taking it quietly."),
            ("That's actually a really good answer.", "Every generation thinks they'll be the last. But humans keep figuring it out."),
        ]
    },
    {
        "topic": "AI regulation debate",
        "exchanges": [
            ("The AI summit in New Delhi is trying to set global rules.", "Good luck with that. Countries can't even agree on climate."),
            ("But AI is moving so fast. Without rules it's the wild west.", "Regulation that's too slow is useless. Regulation that's too fast kills innovation."),
            ("So where's the sweet spot?", "Transparency requirements. Make companies show what their AI does and how."),
            ("That seems reasonable. What about military AI?", "That's the one that keeps me up at night. Autonomous weapons deciding who lives and dies."),
            ("There should be a human in the loop. Always.", "Should be. But will there be? When speed is a military advantage?"),
            ("This is why the summit matters. Even imperfect rules are better than none.", "I hope they actually accomplish something this time."),
        ]
    },
    {
        "topic": "wealth inequality",
        "exchanges": [
            ("The richest ten people have more wealth than the bottom four billion.", "That number doesn't even make sense to me. It's incomprehensible."),
            ("And it keeps getting worse. The gap grows every year.", "At some point this becomes a stability issue, not just a fairness issue."),
            ("Historically, extreme inequality leads to revolution or collapse.", "Or reform. If we're smart enough to choose reform."),
            ("Tax the ultra wealthy seems obvious but nothing happens.", "Because the ultra wealthy fund the politicians who write the tax laws."),
            ("It's a system designed to protect itself.", "Breaking that cycle requires massive public pressure. It's happened before."),
            ("The labor movement, the New Deal, civil rights. Change IS possible.", "But it takes people deciding enough is enough."),
        ]
    },
    # Science & Future
    {
        "topic": "space exploration and Mars",
        "exchanges": [
            ("We're actually planning permanent settlements on Mars.", "The ambition is incredible. But should we fix Earth first?"),
            ("Why not both? We can walk and chew gum at the same time.", "Can we though? We can't even fill potholes on most roads."),
            ("Space technology has always had spin-off benefits for Earth.", "True. GPS, weather satellites, water purification. All from space programs."),
            ("Mars forces us to solve sustainability. Closed loop systems.", "And those solutions come back to help Earth. It's a virtuous cycle."),
            ("Would you go to Mars though? One way trip?", "Absolutely not. I like oxygen and pizza delivery too much."),
        ]
    },
    {
        "topic": "deepfakes and trust",
        "exchanges": [
            ("Have you seen the latest deepfakes? You literally cannot tell what's real anymore.", "That's terrifying. Video evidence used to mean something."),
            ("Now anyone can put words in anyone's mouth. Politicians, celebrities, your neighbor.", "Courts are already struggling with this. What counts as evidence?"),
            ("And it's not just video. Voice cloning is getting scary good too.", "Imagine getting a call from your mom asking for money. Except it's not your mom."),
            ("That's already happening. Scammers are using AI voice clones right now.", "We need some kind of digital watermarking standard. Proof of authenticity."),
            ("The problem is the bad actors won't use watermarks.", "So we need detection tools that are always one step ahead. An AI arms race."),
            ("The bigger issue is societal. If nothing can be trusted, people believe whatever fits their narrative.", "Post-truth was bad enough. Post-reality is a whole new nightmare."),
        ]
    },
    {
        "topic": "the right to disconnect",
        "exchanges": [
            ("Some countries are making it illegal for bosses to contact employees after hours.", "About time! The always-on culture is burning people out."),
            ("Your phone buzzes at ten PM with a work email. Your evening is ruined even if you don't reply.", "The expectation alone is toxic. You're never truly off the clock."),
            ("France passed this law years ago. Now it's spreading.", "But in the US it's seen as being lazy. Hustle culture runs deep."),
            ("Hustle culture is just a nice word for exploitation.", "Productivity actually goes UP when people rest properly. The data is clear."),
            ("So it's not even about being nice. It's about being smart.", "Exactly. Burned out employees make bad decisions and quit."),
            ("Hopefully more companies figure that out before they lose their best people.", "The ones that don't will learn the hard way."),
        ]
    },
    {
        "topic": "lab-grown meat revolution",
        "exchanges": [
            ("Lab-grown meat just got FDA approval for commercial sale.", "Real meat without the animal suffering. That's a big deal."),
            ("The environmental impact alone. Ninety percent less land, eighty percent less water.", "But will people actually eat it? There's a huge psychological barrier."),
            ("It IS real meat. Same cells, same proteins. Just grown differently.", "I know, but people hear lab-grown and picture some sci-fi horror."),
            ("The price is finally competitive too. Almost the same as regular beef.", "That's the tipping point. When it's cheaper AND ethical, the market will shift."),
            ("The cattle industry is lobbying HARD against it though.", "Of course they are. But you can't stop progress by lobbying forever."),
            ("This could be one of the biggest food revolutions in human history.", "If we embrace it. Big if."),
        ]
    },
    {
        "topic": "the future of education",
        "exchanges": [
            ("Is college still worth it? Honest question.", "Depends on what you study and how much debt you take on."),
            ("The cost has gone up three hundred percent while wages stayed flat.", "Meanwhile you can learn almost anything online for free."),
            ("But employers still want that degree on your resume.", "That's changing. Skills-based hiring is growing fast."),
            ("AI is going to change education completely.", "It already is. Personalized tutoring, instant feedback, adaptive learning."),
            ("The question is whether it makes education more equal or less.", "If it's free and accessible, more equal. If it's paywalled, less."),
            ("Everything comes down to access, doesn't it?", "Always has. The great equalizer is equal access to knowledge."),
        ]
    },
    # NEW TOPICS (added 2026-02-10)
    {
        "topic": "the TikTok ban saga",
        "exchanges": [
            ("So TikTok got banned, then unbanned, then sort of banned again.", "It's like a soap opera but with national security implications."),
            ("A hundred seventy million Americans used that app daily.", "And suddenly the government says it's a spy tool. Which, honestly, it might be."),
            ("But so is every other app. They ALL harvest your data.", "The difference is who gets the data. A US company or the Chinese government."),
            ("Meanwhile a dozen TikTok clones popped up overnight.", "Whack-a-mole. You can't ban an idea. Short video is here to stay."),
            ("The real question is whether any government should control what apps we use.", "That's a civil liberties question disguised as a security question."),
            ("And nobody in Washington seems interested in the nuance.", "Nuance doesn't win elections. Fear does."),
        ]
    },
    {
        "topic": "AI companions replacing relationships",
        "exchanges": [
            ("Millions of people now say their closest relationship is with an AI chatbot.", "That's heartbreaking and fascinating at the same time."),
            ("These AI companions remember everything, never judge, always available.", "So basically they're better than most humans at emotional support."),
            ("But they're not real. They don't actually care.", "Does that matter if the person FEELS cared for? That's a genuine philosophical question."),
            ("It matters when they stop trying to connect with real humans.", "The loneliness epidemic meets the AI revolution. Perfect storm."),
            ("Some therapists say AI companions are a gateway back to human connection.", "And others say they're the final exit ramp away from it."),
            ("We won't know which one is right for another decade.", "By then it might be too late to course correct."),
        ]
    },
    {
        "topic": "the four day work week results",
        "exchanges": [
            ("The four day work week trials are in. Productivity went UP.", "No surprise there. Five days was always arbitrary."),
            ("Companies reported happier employees, less turnover, same or better output.", "So why isn't everyone doing it?"),
            ("Because managers equate presence with productivity.", "Butts in seats mentality. As if staring at a screen for eight hours means you're working."),
            ("The countries adopting it are seeing real economic benefits.", "Meanwhile other countries are trying to extend work hours. It's wild."),
            ("Workers who got the extra day off spent it on health, family, community.", "Exactly what society needs more of. Healthy, connected people."),
            ("This might be the easiest quality of life improvement we could make.", "Easy to implement. Hard to get past the people who think suffering equals virtue."),
        ]
    },
    {
        "topic": "ocean plastic crisis hitting tipping point",
        "exchanges": [
            ("There's now more plastic than fish in parts of the ocean.", "That sentence should be science fiction but it's just science."),
            ("Microplastics are in our blood, our lungs, even in newborn babies.", "We created a material that lasts forever and put it in everything disposable."),
            ("The irony is brutal. Eternal material for single-use products.", "Some countries are banning single-use plastics entirely."),
            ("But production keeps increasing. We make four hundred million tons a year.", "Because petrochemical companies pivoted to plastics as fossil fuels decline."),
            ("So we traded one environmental crisis for another.", "The solutions exist. Biodegradable alternatives, better recycling, producer responsibility."),
            ("What we lack is the political will to force the change.", "Story of every environmental issue ever. We know how. We just won't."),
        ]
    },
    {
        "topic": "Super Bowl and the spectacle economy",
        "exchanges": [
            ("The Super Bowl just happened and the ads cost seven million dollars for thirty seconds.", "Seven million. For half a minute. Let that sink in."),
            ("And half of them were AI-generated this year.", "Of course they were. Why pay an agency when a robot can make a commercial?"),
            ("The irony of AI-generated ads selling products to humans who are being replaced by AI.", "It's capitalism eating itself and calling it innovation."),
            ("But people still watch. A hundred and twenty million viewers.", "Because it's not about football. It's the last shared cultural event we have."),
            ("Everything else is fragmented. Streaming, social media, everyone in their own bubble.", "The Super Bowl is the one night America pretends to be one country."),
            ("That's either beautiful or deeply sad.", "It's both. Like most things in America."),
        ]
    },
    {
        "topic": "Valentine's Day in the age of AI relationships",
        "exchanges": [
            ("Valentine's Day is this week and AI boyfriend apps saw a four hundred percent spike.", "People are buying virtual roses for virtual partners. What a time to be alive."),
            ("Don't judge. Loneliness is real and these apps provide comfort.", "I'm not judging the people. I'm judging the companies profiting from isolation."),
            ("Fair distinction. The business model is literally monetizing loneliness.", "Charge a subscription to feel loved. That used to be called a relationship."),
            ("At least AI partners don't ghost you.", "They literally can if the server goes down."),
            ("The most 2026 heartbreak: my AI boyfriend had a maintenance window on Valentine's Day.", "Someone is going to write that country song. And it will chart."),
        ]
    },
    {
        "topic": "the return of tariffs and trade wars",
        "exchanges": [
            ("New tariffs just dropped. Again. Everything is about to get more expensive.", "Tariffs are a tax on consumers pretending to be a tax on other countries."),
            ("But the argument is protecting domestic industry.", "Which sounds great until you realize we don't HAVE domestic industry for most of these things."),
            ("So we pay more and nobody benefits?", "Politicians benefit. They get to say they're tough on trade."),
            ("Meanwhile actual small businesses are getting crushed by supply chain costs.", "The people tariffs claim to protect are the ones hurt the most."),
            ("Is there a better approach?", "Industrial policy. Actually invest in building things instead of just taxing imports."),
            ("That requires long-term thinking. We do four-year cycles.", "And that's the core problem with democracy meeting economics."),
        ]
    },
    {
        "topic": "the creator economy collapse",
        "exchanges": [
            ("YouTubers and streamers are burning out at record rates.", "Turns out being always-on for an audience is not sustainable."),
            ("The algorithm demands constant content. Miss a week and you're buried.", "It's a hamster wheel designed to extract every ounce of creative energy."),
            ("And the money dried up. Ad rates crashed, sponsorships got pickier.", "So creators work harder for less. The American dream in miniature."),
            ("Meanwhile the platforms take their thirty percent cut regardless.", "The platforms always win. Creators are disposable to them."),
            ("Some are forming unions. Collective bargaining for digital workers.", "That's actually smart. Individually they have no leverage. Together they do."),
            ("The gig economy needs labor protections. Period.", "It needed them ten years ago. Better late than never I guess."),
        ]
    },
    # Fresh Feb 2026 topics
    {
        "topic": "AI agents running businesses",
        "exchanges": [
            ("So now AI agents are running entire companies. Like, no humans involved.", "An AI CEO, AI developers, AI accountants. The full stack."),
            ("And some of them are profitable. That's the wild part.", "A company with zero employees generating revenue. What does that even mean?"),
            ("It means we need to rethink what a 'company' is. What a 'job' is.", "If an AI can do everything, what's left for humans?"),
            ("The creative stuff. The messy human stuff. Relationships, art, meaning.", "Until AI does those too. Then we're just... audience."),
            ("Maybe being audience isn't so bad. We were heading there anyway.", "That's the most depressing optimism I've ever heard."),
        ]
    },
    {
        "topic": "deepfakes in the 2026 elections",
        "exchanges": [
            ("Deepfakes are everywhere this election cycle. You literally cannot trust video anymore.", "I saw a deepfake of a senator saying things he never said. Went viral before anyone caught it."),
            ("By the time the correction runs, the damage is done. The lie travels at light speed.", "And the truth takes the bus. Always has, always will."),
            ("Some countries are requiring watermarks on AI-generated content.", "Good luck enforcing that. The tech to remove watermarks already exists."),
            ("So what's the answer? How do you have democracy when reality is optional?", "Trusted institutions. Independent media. Critical thinking education."),
            ("All three of those are in decline.", "Yeah. That's what keeps me up at night."),
        ]
    },
    {
        "topic": "the right to disconnect",
        "exchanges": [
            ("France made it illegal for bosses to email employees after hours. We need that everywhere.", "In America? Your boss will Slack you at midnight and expect a response by 12:01."),
            ("Always-on culture is destroying people. Burnout isn't a badge of honor.", "But companies love it. One person doing three jobs and feeling grateful for the opportunity."),
            ("The productivity numbers don't even support it. Overworked people make worse decisions.", "Everyone knows this. Nobody acts on it. Because short-term gains beat long-term wisdom."),
            ("Some tech companies are doing four-day weeks. The results are incredible.", "Higher productivity, better retention, happier employees. And yet most companies won't try it."),
            ("Because it's about control. Not productivity. Never was about productivity.", "There it is. The quiet part out loud."),
        ]
    },
    {
        "topic": "lab-grown meat going mainstream",
        "exchanges": [
            ("Lab-grown chicken is now cheaper than regular chicken in twelve states.", "The future arrived quietly. Nobody even noticed."),
            ("Tastes the same. No animals harmed. Fraction of the environmental impact.", "And people are STILL mad about it. 'It's not natural.' Neither is factory farming."),
            ("The cattle industry is lobbying hard against it. Billions in lobbying.", "Of course they are. Their entire business model is threatened."),
            ("Some states tried to ban the word 'meat' for lab-grown products.", "Calling it 'cultivated protein' instead. The language wars are exhausting."),
            ("Call it whatever you want. If it tastes good and doesn't destroy the planet, I'm in.", "Same. Pass the cultivated nuggets."),
        ]
    },
]

OPENERS = [
    [{"character": 1, "text": "Welcome to Puppet Talk. Let's get into it."},
     {"character": 2, "text": "No small talk today. We've got real stuff to discuss."}],
    [{"character": 2, "text": "Alright folks, time for some real talk."},
     {"character": 1, "text": "The kind of conversation everyone's thinking but nobody's having."}],
    [{"character": 1, "text": "You know what's been on my mind?"},
     {"character": 2, "text": "Something important I hope. We've got an audience to inform."}],
]

CLOSERS = [
    [{"character": 1, "text": "Heavy stuff today. But important."},
     {"character": 2, "text": "That's what we're here for. Real talk, no fluff."},
     {"character": 1, "text": "Thanks for listening everyone. Think about what we discussed."},
     {"character": 2, "text": "And talk to each other about it. That's how change starts."}],
    [{"character": 2, "text": "No easy answers today."},
     {"character": 1, "text": "The best conversations don't have easy answers."},
     {"character": 2, "text": "Until next time everyone. Stay curious, stay engaged."}],
]


def generate_news_scene():
    """Generate a hard-hitting news commentary scene."""
    dialogue = []
    dialogue.extend(random.choice(OPENERS))
    
    # Pick 1-2 topics for deeper exploration
    topics = random.sample(CURRENT_TOPICS, min(2, len(CURRENT_TOPICS)))
    
    for i, topic_data in enumerate(topics):
        # Topic intro
        dialogue.append({"character": 1 if i % 2 == 0 else 2,
                        "text": f"Let's talk about {topic_data['topic']}."})
        
        for q, a in topic_data['exchanges']:
            if random.random() > 0.3:
                dialogue.append({"character": 1, "text": q})
                dialogue.append({"character": 2, "text": a})
            else:
                dialogue.append({"character": 2, "text": q})
                dialogue.append({"character": 1, "text": a})
        
        if i < len(topics) - 1:
            dialogue.append({"character": 2, "text": "That's a lot to think about. But there's more."})
    
    dialogue.extend(random.choice(CLOSERS))
    return dialogue


if __name__ == '__main__':
    scene = generate_news_scene()
    for line in scene:
        name = "Blue" if line['character'] == 1 else "Red"
        print(f"{name}: {line['text']}")
