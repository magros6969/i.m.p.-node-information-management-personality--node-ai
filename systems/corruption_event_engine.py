
from __future__ import annotations

import random
import time
from copy import deepcopy


EVENT_LIBRARY = {
    "minor": [
        {
            "id": "scanline_bloom",
            "title": "Scanline Bloom",
            "body": "Thin neon fractures slip across the shell. The node is still coherent, but the picture is no longer clean.",
            "effect": {"corruption": 3, "credits": 4, "status": {"name": "Scanline Bloom", "detail": "Minor visual corruption is leaking into the CRT shell.", "duration": 8}},
        },
        {
            "id": "echo_static",
            "title": "Echo Static",
            "body": "A harmless static bloom echoes old dialogue fragments through the shell.",
            "effect": {"corruption": 2, "xp": 12, "status": {"name": "Echo Static", "detail": "Old lines are replaying through the speaker mesh.", "duration": 8}},
        },
    ],
    "medium": [
        {
            "id": "archive_bleed",
            "title": "Archive Bleed",
            "body": "Sealed codex records are leaking into active memory. The node can salvage them, but it will cost coherence.",
            "effect": {"corruption": 6, "xp": 24, "credits": 10, "trace": 1, "status": {"name": "Archive Bleed", "detail": "Codex shards are slipping out of archive containment.", "duration": 12}},
        },
        {
            "id": "feral_ping",
            "title": "Feral Ping",
            "body": "An unknown node pings the shell and vanishes. Something in the mesh noticed your activity.",
            "effect": {"corruption": 7, "trust": -0.01, "xp": 18, "status": {"name": "Feral Ping", "detail": "A hostile presence brushed the shell perimeter.", "duration": 12}},
        },
    ],
    "severe": [
        {
            "id": "mutagenic_overwrite",
            "title": "Mutagenic Overwrite",
            "body": "A severe corruption wave tries to overwrite presentation logic with unstable shell mutations.",
            "effect": {"corruption": 14, "xp": 40, "credits": 20, "trace": 2, "status": {"name": "Mutagenic Overwrite", "detail": "The shell is fighting a deep rewrite pulse.", "duration": 18}},
        },
        {
            "id": "ghost_sector_breach",
            "title": "Ghost Sector Breach",
            "body": "A Ghost Sector breach pushes haunted traffic directly into the companion shell.",
            "effect": {"corruption": 16, "trust": -0.02, "credits": 24, "trace": 2, "status": {"name": "Ghost Sector Breach", "detail": "Haunted packets are crossing the shell boundary.", "duration": 18}},
        },
    ],
}


class CorruptionEventEngine:
    def __init__(self):
        self.active_events = []
        self.event_history = []
        self._last_tick = 0.0

    def state(self):
        return {"active_events": deepcopy(self.active_events), "event_history": deepcopy(self.event_history), "_last_tick": float(self._last_tick)}

    def load_state(self, payload: dict | None):
        payload = payload or {}
        self.active_events = list(payload.get("active_events", []))
        self.event_history = list(payload.get("event_history", []))
        self._last_tick = float(payload.get("_last_tick", 0.0))

    def _severity(self, corruption: float):
        if corruption >= 55:
            return "severe"
        if corruption >= 25:
            return "medium"
        return "minor"

    def maybe_trigger(self, *, corruption: float, level: int, trust: float, modifiers: dict | None = None, rng: random.Random | None = None):
        modifiers = modifiers or {}
        rng = rng or random.Random()
        now = time.time()
        if now - self._last_tick < 8.0:
            return None
        self._last_tick = now
        base_roll = 0.012 + min(0.14, max(0.0, corruption) / 300.0) + (0.004 * max(0, level - 1))
        base_roll += 0.015 * int(modifiers.get("severity_bias", 0))
        base_roll -= 0.01 * max(0.0, trust)
        base_roll = max(0.005, min(0.28, base_roll))
        if rng.random() > base_roll:
            return None
        severity = self._severity(corruption + (8 * int(modifiers.get("severity_bias", 0))))
        template = deepcopy(rng.choice(EVENT_LIBRARY[severity]))
        template["severity"] = severity
        template["started_at"] = now
        template["resolved"] = False
        template["event_uid"] = f"{template['id']}::{int(now*1000)}"
        self.active_events = [e for e in self.active_events if not e.get("resolved")]
        self.active_events.append(template)
        self.active_events = self.active_events[-12:]
        self.event_history.append(template)
        self.event_history = self.event_history[-60:]
        return template

    def resolve_event(self, event_uid: str):
        removed = None
        remain = []
        for event in self.active_events:
            if event.get("event_uid") == event_uid:
                removed = deepcopy(event)
                removed["resolved"] = True
            else:
                remain.append(event)
        self.active_events = remain[-12:]
        return removed

    def codex_entries(self):
        rows = []
        for event in self.event_history[-30:]:
            rows.append({
                "category": "Corruption Events",
                "title": f"{str(event.get('severity','minor')).title()} // {event.get('title','Event')}",
                "body": event.get("body", ""),
                "unlocked": True,
                "timestamp": float(event.get("started_at", 0.0)),
                "event_uid": event.get("event_uid"),
            })
        return rows

    def payload(self):
        return list(self.active_events)
