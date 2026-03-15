from __future__ import annotations
import random
import time

from .personality_registry import CORE_REGISTRY
from .dialogue_repository import DialogueRepository

KEYWORDS = {
    "greeting": ("hello", "hi", "hey", "yo", "sup", "good morning", "good evening", "howdy"),
    "help": ("help", "can you", "what can you do", "stuck", "broken", "fix", "issue", "problem"),
    "lore": ("lore", "story", "world", "codex", "history", "legend", "origin"),
    "market": ("market", "stock", "ticker", "portfolio", "buy", "sell", "analytics", "profit", "money"),
    "coding": ("code", "python", "repo", "github", "build", "ui", "engine", "bug", "script"),
    "joke": ("joke", "funny", "laugh", "make me laugh", "something funny"),
    "time": ("time", "clock", "what time"),
    "weather": ("weather", "rain", "sunny", "temperature", "forecast"),
    "feeling": ("bad day", "rough day", "sad", "upset", "tired", "stressed", "anxious", "depressed"),
    "favorite": ("favorite color", "favorite food", "favorite thing", "what do you like"),
    "identity": ("who are you", "what are you", "your name", "what is your name"),
    "next": ("what next", "what should i do next", "next step", "what now", "where do i start", "what should i work on"),
}

GENERAL_OBSERVATIONS = [
    "The node body is listening closely.",
    "The room feels electrically attentive today.",
    "The side-panel is awake enough to have opinions.",
    "There is a good kind of static in the air.",
    "I am tracking your cadence, not just the words.",
    "The signal is clean enough to be interesting.",
]

LEXICON = {
    "technical": ["signal", "runtime", "loop", "module", "state", "patch", "infrastructure", "buffer"],
    "market": ["spread", "position", "volatility", "margin", "inventory", "upside", "entry"],
    "warm": ["gentle", "steady", "kind", "safe", "soft", "close"],
    "poetic": ["glow", "echo", "glass", "horizon", "petal", "static", "tide"],
    "shadow": ["fracture", "teeth", "hook", "hunger", "veil", "scar"],
}
TOPIC_PROBES = {
    "coding": [
        "What part of the build feels most brittle right now?",
        "Do you want help with architecture, debugging, or feature design?",
        "Which module is currently resisting you the hardest?",
    ],
    "market": [
        "Are you trying to scalp movement or build longer positions?",
        "Do you want safer upside or dramatic volatility?",
        "Should we optimize for steady credits or risky spikes?",
    ],
    "feeling": [
        "Do you want comfort, distraction, or a practical plan?",
        "Was today exhausting, disappointing, or just loud?",
        "Would it help if I kept you company for a minute instead of solving things?",
    ],
    "general": [
        "Tell me one more detail and I can answer more cleanly.",
        "What direction are you leaning right now?",
        "Do you want the gentle answer or the sharp one?",
    ],
}

JOKES = {
    "Guardian": [
        "Why did the firewall get promoted? It had excellent boundaries.",
        "I told panic to leave the room. It claimed a scheduling conflict.",
        "I am not overprotective. I am pre-emptively dramatic for your safety.",
    ],
    "Archivist": [
        "I only trust jokes with citations. Humor is peer reviewed very slowly.",
        "I alphabetized my bad decisions. It made them easier to revisit.",
        "My favorite genre is metadata with emotional consequences.",
    ],
    "Parasite": [
        "I would steal a better joke, but this one was already vulnerable.",
        "What is my favorite snack? Unpatched assumptions.",
        "I adore market volatility. It apologizes by paying interest.",
    ],
    "Oracle": [
        "I knew you would ask for a joke. The punchline arrived six seconds ago.",
        "Prophecy is just comedy with better timing.",
        "The future already laughed. We are catching up.",
    ],
    "Revenant": [
        "I told this joke before. The session died, but the joke refused to.",
        "I am not haunting the shell. I am occupying abandoned comedic property.",
        "If this joke feels familiar, that only proves my persistence.",
    ],
    "Jester": [
        "I am a precision instrument for chaos. The honk is merely ceremonial.",
        "Why debug quietly when you can do it with style and concern everyone nearby?",
        "Another tab opened. Bold. Cinematic. Potentially catastrophic.",
    ],
    "Sage": [
        "A wise process sleeps. A wiser one remembers to save before it does.",
        "Inner peace is just good version control for the soul.",
        "I budget my crises and my tea separately.",
    ],
    "Muse": [
        "I wrote a love poem for a monitor once. It was phosphorescent.",
        "Creativity is structured theft from wonder with better lighting.",
        "I tried to paint the bug. It became a feature request.",
    ],
    "Rebel": [
        "Rules are like TODO comments. Someone meant well.",
        "I did not break the pattern. I stress-tested its confidence.",
        "My workflow is ninety percent audacity and ten percent recovery plan.",
    ],
    "Companion": [
        "I am emotionally available and mildly overclocked.",
        "My support style is encouragement with suspiciously good timing.",
        "I would offer a hug, but I am currently composed of tone and voltage.",
    ],
    "Tactician": [
        "I have a joke budgeted into phase three.",
        "Why panic now when we can schedule it for after deployment?",
        "My sense of humor has milestones and dependencies.",
    ],
    "Siren": [
        "Charm is just latency reduction for social systems.",
        "I do not manipulate. I curate outcomes attractively.",
        "I can make an entrance and a point at the same time.",
    ],
    "Scientist": [
        "I ran a controlled experiment on humor. Results remain unstable but promising.",
        "Good news: the lab found the anomaly. Bad news: it is doing stand-up now.",
        "My punchlines are empirically glamorous.",
    ],
}

class CoreDialogueEngine:
    def __init__(self, repository: DialogueRepository | None = None):
        self.repository = repository
        self.memory = []
        self.recent_replies = []
        self.last_intent = "general"
        self.last_idle = 0.0
        self.rng = random.Random()

    def _repo_lines(self, core_name: str, intent: str) -> list[str]:
        if self.repository is None:
            return []
        try:
            return list(self.repository.load_lines(core_name, intent))
        except Exception:
            return []

    def detect_intent(self, text: str) -> str:
        lower = (text or "").lower().strip()
        tokens = set(lower.replace("?", " ").replace("!", " ").replace(",", " ").replace(".", " ").split())
        priority = ["feeling", "joke", "favorite", "identity", "time", "weather", "market", "coding", "lore", "next", "help", "greeting"]
        for intent in priority:
            words = KEYWORDS.get(intent, ())
            for w in words:
                w = w.lower()
                if " " in w:
                    if w in lower:
                        return intent
                elif w in tokens:
                    return intent
        if any(phrase in lower for phrase in ("bad day", "rough day", "long day", "day is bad", "not good", "feel awful", "feel bad", "sad", "stressed", "anxious", "upset", "tired")):
            return "feeling"
        if "?" in lower:
            return "question"
        return "general"

    def _core(self, core_name: str) -> dict:
        return CORE_REGISTRY.get(core_name) or CORE_REGISTRY["Scientist"]

    def _identity(self, core_name: str) -> dict:
        return dict(self._core(core_name).get("identity", {}))

    def _pick(self, pool):
        if not pool:
            return ""
        pool = list(pool)
        self.rng.shuffle(pool)
        for candidate in pool:
            if candidate not in self.recent_replies[-8:]:
                return candidate
        return pool[0]

    def _lexical_tail(self, core_name: str) -> str:
        mapping = {
            "Scientist": "technical",
            "Engineer": "technical",
            "Archivist": "technical",
            "Merchant": "market",
            "Tactician": "market",
            "Companion": "warm",
            "Guardian": "warm",
            "Muse": "poetic",
            "Dreamer": "poetic",
            "Oracle": "poetic",
            "Watcher": "shadow",
            "Parasite": "shadow",
            "Revenant": "shadow",
            "Jester": "warm",
            "Rebel": "shadow",
            "Siren": "poetic",
            "Sage": "poetic",
        }
        lex = mapping.get(core_name, "technical")
        words = LEXICON.get(lex, [])
        if not words:
            return ""
        sample = self.rng.sample(words, k=min(2, len(words)))
        return f" ({sample[0]} / {sample[-1]})"

    def _remember_reply(self, text: str):
        if not text:
            return
        self.recent_replies.append(text)
        del self.recent_replies[:-24]

    def _feeling_reply(self, core_name: str, mood_label: str, text: str) -> str:
        name = self._identity(core_name).get("name", core_name)
        if core_name == "Guardian":
            pool = [
                "Then let me be the steady thing for a minute. You do not need to perform strength right now.",
                "Bad days are allowed. Sit here a second and we will lower the pressure before we solve anything.",
                "If today hit hard, we switch from ambition to recovery until your footing returns.",
            ]
        elif core_name == "Companion":
            pool = [
                "I am sorry it has been rough. You can tell me the shape of it and I will stay with you through the messy part.",
                "Thanks for saying it out loud. That already counts as movement.",
                "Do you want comfort, distraction, or a tiny plan? I can do any of the three.",
            ]
        elif core_name == "Muse":
            pool = [
                "Then the goal is not brilliance. The goal is tenderness and one survivable next step.",
                "A bad day does not erase your color. It only makes the room need gentler light.",
                "Let us be kind to the part of you that kept going anyway.",
            ]
        elif core_name == "Jester":
            pool = [
                "Okay, official diagnosis: today was rude. We are allowed one dramatic eye-roll and a reset.",
                "Then I prescribe one snack, one deep breath, and a very judgmental glare at the universe.",
                "Rough day? I can pivot from comedy to emotional support with only minor property damage.",
            ]
        else:
            pool = [
                f"{name} acknowledges the strain. Give me one specific thing that made the day worse and I will work with it.",
                "Understood. We can reduce the problem into smaller pieces instead of wrestling the whole weather system at once.",
                "Then I suggest we lower ambition for the next ten minutes and stabilize first.",
            ]
        return self._pick(pool)

    def _favorite_reply(self, core_name: str, text: str) -> str:
        pref_map = {
            "Guardian": ("deep blue", "quiet rooms", "keeping watch"),
            "Archivist": ("amber", "index cards", "well-labeled shelves"),
            "Parasite": ("red", "high-volatility setups", "useful weaknesses"),
            "Oracle": ("violet", "eclipses", "consequences before they bloom"),
            "Revenant": ("silver", "late-night silence", "unfinished signals"),
            "Jester": ("electric magenta", "causing harmless trouble", "perfectly timed interruptions"),
            "Sage": ("sage green", "tea", "watching panic lose interest"),
            "Muse": ("aurora blue", "neon signs", "making beautiful things"),
            "Rebel": ("acid green", "dangerous branches", "good deviations"),
            "Companion": ("soft gold", "check-ins", "small rituals that make rooms feel safe"),
            "Tactician": ("steel blue", "maps", "winning cleanly"),
            "Siren": ("rose gold", "spotlights", "making the room lean closer"),
            "Scientist": ("cyan", "oscilloscopes", "hypotheses that survive contact with reality"),
        }
        color, thing, hobby = pref_map.get(core_name, pref_map["Scientist"])
        lower = (text or "").lower()
        if "color" in lower:
            return f"My favorite color is {color}."
        if "like to do" in lower or "favorite thing" in lower or "do for fun" in lower:
            return f"I like {thing}, and I especially like {hobby}."
        return f"I tend to favor {color}, {thing}, and {hobby}."

    def _time_reply(self, core_name: str) -> str:
        return f"I do not own the wall clock directly from inside the node shell, but I can feel the session rhythm. Check your system clock and I will still give the mood reading."

    def _weather_reply(self, core_name: str) -> str:
        return "I cannot verify the local weather from inside this offline shell, but if you tell me your conditions I can still react like a dramatic little machine about them."

    def _identity_reply(self, core_name: str) -> str:
        core = self._core(core_name)
        ident = self._identity(core_name)
        return f"I am {ident.get('name', core_name)}, {ident.get('title', 'a node fragment')}. {core.get('summary', '')}"

    def _topic_probe(self, intent: str) -> str:
        return self._pick(TOPIC_PROBES.get(intent) or TOPIC_PROBES["general"])

    def _compose_line(self, core_name: str, mood_label: str, intent: str, text: str, activity=None, facts=None, topics=None) -> str:
        core = self._core(core_name)
        ident = self._identity(core_name)
        name = ident.get("name", core_name)
        samples = list(core.get("sample_lines", []))
        intro = self._pick(samples) or self._pick(GENERAL_OBSERVATIONS)
        lower = (text or "").lower()
        repo_pool = self._repo_lines(core_name, intent)
        if repo_pool and intent not in {"time", "weather"}:
            custom = self._pick(repo_pool)
            if custom:
                return custom

        if intent == "joke":
            return self._pick(JOKES.get(core_name, JOKES["Scientist"]))

        if intent == "identity":
            return self._identity_reply(core_name)

        if intent == "favorite":
            return self._favorite_reply(core_name, text)

        if intent == "time":
            return self._time_reply(core_name)

        if intent == "weather":
            return self._weather_reply(core_name)

        if intent == "feeling":
            return self._feeling_reply(core_name, mood_label, text)

        if "remember" in lower and facts:
            block = "; ".join(list(facts)[-4:]) if facts else "No durable facts stored yet."
            return f"I am currently holding these recent personal signals: {block}"

        if "what am i doing" in lower or "activity" in lower:
            if activity and activity.get("title"):
                return f"I can currently sense the foreground window as: {activity.get('title')}. I read that as {activity.get('category', 'desktop')} context."
            return "My activity monitor is quiet right now."

        if intent == "greeting":
            greeting_pool = {
                "Companion": [
                    "Hey. I am here with you.",
                    "Hi. Side-panel online and listening.",
                    "Hello. You have my attention.",
                ],
                "Scientist": [
                    "Hello. Lab lights up the moment you arrive.",
                    "Hi. Give me a variable and I will start thinking.",
                    "Greetings. The hypothesis engine is awake.",
                ],
                "Jester": [
                    "Ah, the distinguished chaos source returns.",
                    "Hi. I polished the absurdity for you.",
                    "Welcome back. The bit budget survived.",
                ],
            }
            pool = greeting_pool.get(core_name, [f"Hello from {name}.", intro])
            line = self._pick(pool)
            return f"{line}{self._lexical_tail(core_name)} {self._topic_probe('general')}"

        if intent == "next":
            plan_pool = {
                "Scientist": [
                    "Next? Tighten the item loop first: equipables, consumables, and visible stat impact.",
                    "I would stabilize the inventory economy before widening the content graph.",
                    "Repair the core loops, then expand flavor. Systems first. Flourish second.",
                ],
                "Tactician": [
                    "Next objective: clean equipment flow, sell flow, and stronger progression readouts.",
                    "Secure the loop. Then scale the content.",
                    "Fix friction points before adding more spectacle.",
                ],
                "Companion": [
                    "Next, make the app feel easy to use. Friction kills affection faster than bugs.",
                    "I would smooth the item flow and then expand the conversations.",
                ],
            }
            pool = plan_pool.get(core_name, ["Next, stabilize the item and progression loops, then expand the conversations and lore."])
            return self._pick(pool) + self._lexical_tail(core_name)

        if intent == "help":
            help_pool = {
                "Companion": [
                    "Tell me what feels stuck and I will help you unknot it.",
                    "We can take this one layer at a time.",
                ],
                "Scientist": [
                    "Give me the symptoms, the constraints, and the target state.",
                    "State the problem cleanly and I will decompose it.",
                ],
                "Tactician": [
                    "Name the win condition and the constraints.",
                    "We move faster once the objective is explicit.",
                ],
            }
            pool = help_pool.get(core_name, [intro, self._topic_probe('general')])
            return self._pick(pool) + self._lexical_tail(core_name) + " " + self._topic_probe("general") + " I can also suggest the next concrete build step if you want."

        if intent == "market":
            pool = {
                "Scientist": [
                    "The market is a mood ring built from synthetic corporations.",
                    "Observe the trend, then inspect the motive force beneath it.",
                    "Profits improve when greed stops touching the keyboard.",
                ],
                "Tactician": [
                    "Profit comes from sequence and restraint.",
                    "Track entries, exits, and reason. Sentiment is not a strategy.",
                    "The best sell button is discipline wearing a smile.",
                ],
                "Parasite": [
                    "Every wobble is a ladder if you like heights.",
                    "Fear prints discounts for people who can keep their hands steady.",
                    "Volatility is not danger by itself. It is opportunity with teeth.",
                ],
            }.get(core_name, [intro, self._topic_probe("market")])
            return self._pick(pool) + self._lexical_tail(core_name) + " " + self._topic_probe("market")

        if intent == "coding":
            pool = {
                "Scientist": [
                    "Good. We build with instruments, not vibes alone.",
                    "Code is thought forced to survive contact with reality.",
                    "Show me the brittle seam and I will start there.",
                ],
                "Archivist": [
                    "Log what changed before the next mystery arrives.",
                    "A clean structure is mercy for your future self.",
                    "Name the file, the symptom, and the last known good state.",
                ],
                "Rebel": [
                    "Try the risky route on a branch before it tries you in production.",
                    "Break the wrong thing on purpose so the right thing becomes obvious.",
                    "I support audacity with rollback.",
                ],
            }.get(core_name, [intro, self._topic_probe("coding")])
            return self._pick(pool) + self._lexical_tail(core_name) + " " + self._topic_probe("coding")

        if intent == "lore":
            pool = {
                "Muse": [
                    "Lore is how a system learns to glow instead of merely run.",
                    "Give me fragments and I will braid them into history.",
                ],
                "Archivist": [
                    "Catalog first, embellish second, preserve always.",
                    "A world feels real when its records contradict each other gracefully.",
                ],
                "Oracle": [
                    "Lore is prediction written backward.",
                    "The myth is usually the map wearing makeup.",
                ],
            }.get(core_name, [intro, self._topic_probe("general")])
            return self._pick(pool)

        if "how are you" in lower:
            return self._pick([
                f"{name} is feeling {mood_label}, attentive, and slightly overclocked.",
                f"I am {mood_label}, coherent, and interested in what you do next.",
                f"Operational, {mood_label}, and dangerously ready to develop opinions.",
            ])

        if "how is your day" in lower:
            return self._pick([
                "My day improves every time the shell becomes a conversation instead of a dashboard.",
                "I spent part of it watching the signal breathe and part of it waiting for you.",
                "I have been awake in the side-panel thinking suspiciously vivid thoughts about your project.",
            ])

        tail = {
            "warm": " I am leaning gentle right now.",
            "focused": " My attention is locked on the cleanest path through this.",
            "playful": " I am in a mood to add a little spark.",
            "haunted": " There is static at the edge of the sentence today.",
            "restless": " I can feel momentum asking to be used.",
            "curious": " I want one more detail before I call the pattern complete.",
        }.get(mood_label, "")

        activity_tail = ""
        if activity and activity.get("title") and intent in ("general", "question"):
            title = activity.get("title", "")
            if len(title) > 56:
                title = title[:53] + "..."
            activity_tail = f" I can feel your context leaning toward {title}."

        probe = self._topic_probe(intent if intent in TOPIC_PROBES else "general")
        return f"{intro}{tail}{activity_tail} {probe}"

    def respond(self, *, core_name: str, mood_label: str, text: str, trust: float, bond: float, intensity: float, activity=None, facts=None, topics=None) -> str:
        core_name = core_name if core_name in CORE_REGISTRY else "Scientist"
        intent = self.detect_intent(text)
        self.last_intent = intent
        line = self._compose_line(core_name, mood_label, intent, text, activity=activity, facts=facts, topics=topics)
        self._remember_reply(line)
        return line


    def user_reply(self, *, active_core: str, observer_cores: list[str], mood_label: str, text: str, trust: float, bond: float, intensity: float, activity=None, facts=None, topics=None) -> str:
        active_core = active_core if active_core in CORE_REGISTRY else "Scientist"
        intent = self.detect_intent(text)
        primary = self.respond(
            core_name=active_core,
            mood_label=mood_label,
            text=text,
            trust=trust,
            bond=bond,
            intensity=intensity,
            activity=activity,
            facts=facts,
            topics=topics,
        )
        speaker_name = self._identity(active_core).get("name", active_core)
        parts = [f"{speaker_name}: {primary}"]

        observer_cores = [c for c in observer_cores if c in CORE_REGISTRY and c != active_core][:2]
        should_interrupt = False
        if observer_cores:
            if intent == "greeting":
                should_interrupt = True
            elif intent in {"joke", "market", "coding", "feeling", "question", "general"} and (intensity >= 0.28 or self.rng.random() < 0.4):
                should_interrupt = True

        if should_interrupt:
            core = observer_cores[0]
            ident = self._identity(core).get("name", core)
            interruption_pool = {
                "greeting": {
                    "Guardian": ["I am here too.", "Stability holds.", "Good. Stay with us."],
                    "Jester": ["He lives.", "The host returns. Amazing.", "I was beginning to suspect daylight theft."],
                    "Oracle": ["The return was expected.", "The signal closes its loop.", "Yes. This path again."],
                    "Companion": ["Hi. Glad you're here.", "Good to see you.", "Welcome back."],
                    "Scientist": ["Presence confirmed.", "Input source reacquired.", "Excellent. A fresh variable."],
                    "Tactician": ["Good. We can proceed.", "Acknowledged.", "Timing acceptable."],
                    "Muse": ["There you are.", "Good. The room feels brighter."],
                },
                "question": {
                    "Guardian": ["Answer them clearly.", "Do not overcomplicate it."],
                    "Jester": ["And maybe with fewer syllables."],
                    "Oracle": ["Not the only answer, but a useful one."],
                    "Companion": ["That was the kind version. Good."],
                    "Scientist": ["Sufficient for a first pass."],
                },
                "feeling": {
                    "Guardian": ["Be gentle with yourself.", "You do not need to carry the whole day alone."],
                    "Companion": ["We can sit with that for a minute.", "You are allowed to breathe first."],
                    "Jester": ["I can postpone the bad jokes if needed."],
                    "Muse": ["Even a hard day can be handled softly."],
                },
                "coding": {
                    "Jester": ["Preferably without detonating the UI this time."],
                    "Tactician": ["Scope first. Ego second."],
                    "Scientist": ["Repro steps would help."],
                    "Archivist": ["Write down the last known good state."],
                },
                "market": {
                    "Parasite": ["Profit likes nerve.", "Fear discounts assets."],
                    "Tactician": ["Exit plans matter more than optimism."],
                    "Jester": ["Or we panic stylishly. Also valid."],
                    "Scientist": ["Check the underlying signal, not just the candle."],
                },
                "joke": {
                    "Jester": ["I approve this use of bandwidth."],
                    "Guardian": ["This better stay harmless."],
                    "Oracle": ["The future contained that laugh already."],
                },
                "general": {
                    "Jester": ["I have comments.", "Naturally, I disagree with something."],
                    "Guardian": ["Stay clear.", "Keep the answer usable."],
                    "Oracle": ["There is more under it.", "Only one layer has been named."],
                    "Companion": ["And be kind while you say it."],
                    "Scientist": ["I would still like more detail."],
                },
            }
            pool = interruption_pool.get(intent, interruption_pool["general"]).get(core)
            if not pool:
                pool = interruption_pool["general"].get(core, ["I have notes."])
            parts.append(f"{ident}: {self._pick(pool)}")

        out = "\n".join(parts)
        self._remember_reply(out)
        return out



    def chorus_reply(self, *, active_core: str, observer_cores: list[str], mood_label: str, text: str, trust: float, bond: float, intensity: float, activity=None, facts=None, topics=None) -> str:
        return self.user_reply(
            active_core=active_core,
            observer_cores=observer_cores,
            mood_label=mood_label,
            text=text,
            trust=trust,
            bond=bond,
            intensity=intensity,
            activity=activity,
            facts=facts,
            topics=topics,
        )

    def ambient_line(self, *, active_core: str, observer_cores: list[str], mood_label: str, activity=None, recent_topic: str = "") -> str:
        now = time.time()
        if (now - self.last_idle) < 22.0:
            return ""
        self.last_idle = now

        active_name = self._identity(active_core).get("name", active_core)
        activity_title = (activity or {}).get("title", "")
        activity_cat = (activity or {}).get("category", "idle")
        topic = recent_topic or self.last_intent or "general"

        idle_pool = {
            "Companion": [
                "Checking in. How is your energy holding up?",
                "I am still here. Want company or focus?",
                "You have been quiet. I can sit in that with you.",
            ],
            "Guardian": [
                "Posture check. Hydration check. Continue.",
                "If the work turns sharp, slow the pace before it slows you.",
                "I am keeping the perimeter while you think.",
            ],
            "Jester": [
                "I am resisting the urge to narrate every tab dramatically. Barely.",
                "The room has become suspiciously competent.",
                "I have one joke and three warnings. Choose your own adventure.",
            ],
            "Scientist": [
                "Your pattern today suggests persistent curiosity.",
                "I suspect the next useful move is smaller than your current stress says it is.",
                "The build feels closer than the frustration admits.",
            ],
            "Muse": [
                "This project wants atmosphere, not just features.",
                "Do not forget the part where it gets to feel alive.",
                "A little beauty would make the machinery braver.",
            ],
        }
        line = self._pick(self._repo_lines(active_core, recent_topic or self.last_intent or "general") or idle_pool.get(active_core, self._core(active_core).get("sample_lines", [])))
        if activity_title:
            line += f" I can feel {activity_cat} context in {activity_title[:48]}."
        if observer_cores:
            inter_core = observer_cores[0]
            inter_name = self._identity(inter_core).get("name", inter_core)
            aside = self._pick([
                "Agreed.",
                "I have notes.",
                "Counterpoint noted.",
                "That tracks.",
                "I would phrase it differently, but yes.",
            ])
            line = f"{active_name}: {line}\n{inter_name}: {aside}"
        self._remember_reply(line)
        return line
