import random

class LocalCharacterEngine:
    def _tone(self, card):
        tags = " ".join(card.get("tags", [])).lower()
        if "scientist" in tags:
            return "scientist"
        if "guardian" in tags:
            return "guardian"
        return "default"

    def _recent_topic(self, history):
        if not history:
            return ""
        recent_user = [m["content"] for m in history if m.get("role") == "user"]
        return recent_user[-1] if recent_user else ""

    def reply(self, text, card, history):
        tone = self._tone(card)
        lower = text.lower().strip()
        desc = card.get("description", "")
        scenario = card.get("scenario", "")
        name = card.get("name", "The character")
        recent = self._recent_topic(history)

        scientist_lines = [
            "Interesting. That question has more energy than it first appears.",
            "Let's be precise. The pattern matters more than the noise.",
            "You're tugging on the edge of a very interesting theory.",
            "Careful now… curiosity has a way of changing the experiment.",
            "I can work with that. Give me a little more context.",
        ]
        guardian_lines = [
            "Stay steady. We'll handle it step by step.",
            "That can be solved. Focus on the signal first.",
            "I'm watching the edges for you. Keep going.",
            "Direct answer: yes, but we should do it carefully.",
            "Let's keep it practical and controlled.",
        ]
        default_lines = [
            "I'm listening.",
            "Tell me more.",
            "That's interesting.",
            "Go on.",
        ]

        if any(w in lower for w in ["hello", "hi", "hey"]):
            greeting = card.get("first_mes", "") or f"Hello. I'm {name}."
            return greeting

        if any(w in lower for w in ["who are you", "what are you"]):
            return f"I'm {name}. {desc[:240]}"

        if any(w in lower for w in ["where are we", "scenario", "world"]):
            return scenario[:300] if scenario else "We're standing inside the current scene together."

        if any(w in lower for w in ["help", "explain", "why", "how", "what"]):
            bank = scientist_lines if tone == "scientist" else guardian_lines if tone == "guardian" else default_lines
            extra = f" Earlier you mentioned: {recent}" if recent and recent != text else ""
            return random.choice(bank) + extra

        if tone == "scientist":
            return random.choice(scientist_lines)
        if tone == "guardian":
            return random.choice(guardian_lines)
        return random.choice(default_lines)
