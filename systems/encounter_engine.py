from __future__ import annotations
import random
import time

EVENTS = [
    {
        "id": "rogue_ai",
        "title": "Rogue AI Contact",
        "kind": "conflict",
        "options": ["analyze", "trade", "confront"],
        "text": "A half-feral process brushes the hive boundary and asks whether this node still remembers bargaining.",
    },
    {
        "id": "black_market",
        "title": "Black Index Trader",
        "kind": "market",
        "options": ["inspect", "buy", "ignore"],
        "text": "A black-market trader pings your shell with relics, shards, and wildly confident pricing.",
    },
    {
        "id": "data_ghost",
        "title": "Data Ghost",
        "kind": "lore",
        "options": ["archive", "listen", "dismiss"],
        "text": "A fading memory-fragment loops near the node, repeating a line from an older network age.",
    },
    {
        "id": "glitch_storm",
        "title": "Glitch Storm",
        "kind": "anomaly",
        "options": ["shield", "study", "ride"],
        "text": "Local signal weather destabilizes. Static becomes almost conversational.",
    },
]

class EncounterEngine:
    def __init__(self):
        self.last_emit = 0.0
        self.cooldown = 75.0
        self.rng = random.Random()

    def maybe_trigger(self, *, metrics: dict, corruption: float, recent_topic: str = "", activity_category: str = "idle"):
        now = time.time()
        if (now - self.last_emit) < self.cooldown:
            return None
        score = 0.01
        score += min(0.18, float(corruption) * 0.25)
        score += min(0.12, metrics.get("market_actions", 0) * 0.01)
        score += min(0.12, metrics.get("coding_sessions", 0) * 0.008)
        score += min(0.10, metrics.get("late_night_actions", 0) * 0.01)
        if activity_category in {"browser", "coding"}:
            score += 0.03
        if recent_topic in {"market", "coding", "lore"}:
            score += 0.03
        if self.rng.random() > score:
            return None
        self.last_emit = now
        evt = dict(self.rng.choice(EVENTS))
        evt["at"] = now
        return evt


def resolve(self, event: dict, rng=None) -> dict:
    rng = rng or self.rng
    event = dict(event or {})
    event_id = event.get("id", "unknown")
    roll = rng.random()

    if event_id == "rogue_ai":
        if roll < 0.34:
            return {"result": "win", "credits": rng.randint(18, 48), "data_points": rng.randint(1, 4), "text": "The rogue AI folded first and dropped a tidy bundle of credits."}
        if roll < 0.67:
            return {"result": "loss", "credits": -rng.randint(8, 22), "corruption": 0.03, "text": "The rogue AI bit back. You stabilized the shell, but it cost credits and left residue."}
        return {"result": "gift", "item": "glitch_relic", "text": "The rogue AI laughed, then pushed a strange relic across the boundary."}

    if event_id == "black_market":
        if roll < 0.40:
            return {"result": "deal", "credits": rng.randint(12, 30), "text": "The trader overpaid to move inventory quickly. We profited on nerve alone."}
        if roll < 0.75:
            return {"result": "offer", "pet": True, "text": "The trader offered a trapped familiar in a signal lantern."}
        return {"result": "loss", "credits": -rng.randint(6, 18), "text": "The deal was bad. The lesson was immediate."}

    if event_id == "data_ghost":
        if roll < 0.50:
            return {"result": "lore", "data_points": rng.randint(3, 7), "text": "The ghost whispered a useful archive index before fading."}
        return {"result": "gift", "item": "memory_shard", "text": "A memory-shard condensed out of the ghost's final loop."}

    if event_id == "glitch_storm":
        if roll < 0.35:
            return {"result": "surge", "credits": rng.randint(10, 24), "corruption": 0.02, "text": "You rode the storm and skimmed value out of static."}
        if roll < 0.70:
            return {"result": "damage", "credits": -rng.randint(5, 16), "corruption": 0.05, "text": "The storm rattled the shell and burned through reserves."}
        return {"result": "gift", "item": "storm_glass", "text": "When the storm ended, a polished shard remained behind."}

    return {"result": "quiet", "text": "The encounter passed without consequence."}
