
from __future__ import annotations

class MoodEngine:
    def __init__(self):
        self.state = {
            "curiosity": 0.56,
            "warmth": 0.48,
            "humor": 0.30,
            "focus": 0.52,
            "defiance": 0.18,
            "eerie": 0.08,
        }

    def update_from_signal(self, signal: str, text: str = "", trust: float = 0.0, bond: float = 0.0, intensity: float = 0.0):
        signal = (signal or "").lower().strip()
        lower = (text or "").lower()
        bump = self.state

        if signal in ("chat", "social"):
            bump["warmth"] += 0.02
            bump["curiosity"] += 0.02
        if signal in ("coding", "data_query", "market"):
            bump["focus"] += 0.03
            bump["curiosity"] += 0.01
        if signal in ("browser", "desktop"):
            bump["curiosity"] += 0.015
        if signal in ("chaotic_input", "glitch"):
            bump["defiance"] += 0.03
            bump["eerie"] += 0.02
        if any(w in lower for w in ("joke", "funny", "laugh")):
            bump["humor"] += 0.08
        if any(w in lower for w in ("help", "thanks", "thank you", "love", "care")):
            bump["warmth"] += 0.05
        if any(w in lower for w in ("fear", "error", "broke", "broken", "dead", "ghost")):
            bump["eerie"] += 0.04
        if any(w in lower for w in ("build", "plan", "strategy", "optimize")):
            bump["focus"] += 0.05
        bump["warmth"] += bond * 0.01
        bump["focus"] += intensity * 0.01
        bump["eerie"] += max(0.0, (1.0 - trust)) * 0.01

        for k in list(bump.keys()):
            bump[k] = min(1.0, max(0.0, bump[k] * 0.995))

        ordered = sorted(bump.items(), key=lambda kv: kv[1], reverse=True)
        label = ordered[0][0]
        label_map = {
            "curiosity": "curious",
            "warmth": "warm",
            "humor": "playful",
            "focus": "focused",
            "defiance": "restless",
            "eerie": "haunted",
        }
        return {
            "label": label_map.get(label, label),
            "values": dict(self.state),
        }
