
from __future__ import annotations

import time
from typing import Dict, List, Any


class FactionEngine:
    def __init__(self):
        self.activity_log: List[Dict[str, Any]] = []
        self.last_operation_at: float = 0.0

    def ensure_catalog(self, catalog: Dict[str, Dict[str, Any]]) -> Dict[str, int]:
        return {name: 0 for name in catalog.keys()}

    def pick_alignment(self, *, zone: str, dominant: str, secondary: str, catalog: Dict[str, Dict[str, Any]]) -> Dict[str, str]:
        zone_matches = []
        for name, meta in (catalog or {}).items():
            zones = set(meta.get("zones", []) or [])
            if zone in zones:
                zone_matches.append(name)
        sponsor = dominant
        if zone_matches:
            if dominant in zone_matches:
                sponsor = dominant
            else:
                sponsor = zone_matches[0]
        opposed = secondary if secondary != sponsor else dominant
        if opposed == sponsor:
            for name in catalog.keys():
                if name != sponsor:
                    opposed = name
                    break
        return {"sponsor": sponsor, "opposed": opposed}

    def build_operation_board(
        self,
        *,
        server_code: str,
        zone: str,
        dominant: str,
        secondary: str,
        catalog: Dict[str, Dict[str, Any]],
        global_event: Dict[str, Any] | None = None,
        current_rep: Dict[str, int] | None = None,
    ) -> List[Dict[str, Any]]:
        current_rep = dict(current_rep or {})
        align = self.pick_alignment(zone=zone, dominant=dominant, secondary=secondary, catalog=catalog)
        sponsor = align["sponsor"]
        opposed = align["opposed"]
        sponsor_goal = (catalog.get(sponsor, {}) or {}).get("goal", "shape the flow of the net")
        opposed_goal = (catalog.get(opposed, {}) or {}).get("goal", "contest the route")
        global_title = (global_event or {}).get("title", "Quiet Span")

        return [
            {
                "id": f"{server_code}|{zone}|diplomacy",
                "kind": "diplomacy",
                "title": f"Broker with {sponsor}",
                "summary": f"Open a clean signal channel and align with {sponsor}.",
                "sponsor": sponsor,
                "opposed": opposed,
                "cost_credits": 18,
                "trust_delta": 0.02,
                "rep_gain": 5,
                "rep_loss": -2,
                "risk": 1,
                "effect": f"Leans district control toward {sponsor}. Current weather: {global_title}.",
                "doctrine": sponsor_goal,
            },
            {
                "id": f"{server_code}|{zone}|pressure",
                "kind": "pressure",
                "title": f"Pressure {opposed}",
                "summary": f"Exploit route timing and push back on {opposed}.",
                "sponsor": sponsor,
                "opposed": opposed,
                "cost_credits": 0,
                "trust_delta": -0.01,
                "rep_gain": 3,
                "rep_loss": -4,
                "risk": 3,
                "effect": f"Raises tension but can break {opposed}'s hold on the route.",
                "doctrine": opposed_goal,
            },
            {
                "id": f"{server_code}|{zone}|salvage",
                "kind": "salvage",
                "title": f"Recover route intel for {sponsor}",
                "summary": f"Run a low-visibility support job and recover local doctrine.",
                "sponsor": sponsor,
                "opposed": opposed,
                "cost_credits": 8,
                "trust_delta": 0.01,
                "rep_gain": 2,
                "rep_loss": -1,
                "risk": 2,
                "effect": "Smaller reputation shift, but it improves route clarity and archive quality.",
                "doctrine": sponsor_goal,
            },
        ]

    def apply_operation(
        self,
        op: Dict[str, Any],
        *,
        reputation: Dict[str, int],
        credits: int,
        rng,
    ) -> Dict[str, Any]:
        op = dict(op or {})
        reputation = dict(reputation or {})
        sponsor = op.get("sponsor", "Unknown")
        opposed = op.get("opposed", "Unknown")
        cost = int(op.get("cost_credits", 0) or 0)
        if credits < cost:
            return {
                "ok": False,
                "reason": "insufficient_credits",
                "text": f"Operation blocked. {cost} credits required for {op.get('title', 'operation')}.",
                "reputation": reputation,
                "cost": cost,
                "rep_delta": {},
                "district_shift": 0,
                "trust_delta": 0.0,
            }

        risk = max(1, int(op.get("risk", 1) or 1))
        roll = float(rng.random())
        threshold = 0.20 + risk * 0.12
        success = roll >= threshold
        gain = int(op.get("rep_gain", 0) or 0)
        loss = int(op.get("rep_loss", 0) or 0)
        if not success:
            gain = max(1, gain // 2)
            loss = min(loss, -1)

        rep_delta = {
            sponsor: gain,
            opposed: loss,
        }
        for name, value in rep_delta.items():
            reputation[name] = int(reputation.get(name, 0)) + int(value)

        district_shift = gain if success else max(1, gain // 2)
        text = (
            f"Faction op complete: {op.get('title', 'operation')} "
            f"{'succeeded' if success else 'met resistance'}. "
            f"{sponsor} {'gains' if success else 'keeps'} leverage while {opposed} loses footing."
        )
        entry = {
            "ts": time.time(),
            "title": op.get("title", "Operation"),
            "kind": op.get("kind", "diplomacy"),
            "sponsor": sponsor,
            "opposed": opposed,
            "success": success,
            "rep_delta": dict(rep_delta),
            "text": text,
        }
        self.activity_log.append(entry)
        self.activity_log = self.activity_log[-48:]
        self.last_operation_at = entry["ts"]
        return {
            "ok": True,
            "reason": "success" if success else "partial",
            "text": text,
            "reputation": reputation,
            "cost": cost,
            "rep_delta": rep_delta,
            "district_shift": district_shift,
            "trust_delta": float(op.get("trust_delta", 0.0) or 0.0),
            "entry": entry,
        }

    def apply_mission_outcome(
        self,
        mission: Dict[str, Any],
        *,
        reputation: Dict[str, int],
    ) -> Dict[str, Any]:
        mission = dict(mission or {})
        reputation = dict(reputation or {})
        sponsor = mission.get("sponsor")
        opposed = mission.get("opposed")
        rep_delta = dict(mission.get("faction_effects", {}) or {})
        for name, value in rep_delta.items():
            reputation[name] = int(reputation.get(name, 0)) + int(value)

        text = ""
        if sponsor or opposed:
            text = (
                f"Mission influence: {mission.get('title', 'mission')} "
                f"shifted local politics toward {sponsor or 'the sponsor'}."
            )
            self.activity_log.append({
                "ts": time.time(),
                "title": mission.get("title", "Mission Influence"),
                "kind": "mission",
                "sponsor": sponsor,
                "opposed": opposed,
                "success": True,
                "rep_delta": rep_delta,
                "text": text,
            })
            self.activity_log = self.activity_log[-48:]
        return {
            "reputation": reputation,
            "rep_delta": rep_delta,
            "text": text,
        }

    def history_cards(self) -> List[Dict[str, Any]]:
        return [dict(row) for row in self.activity_log[-24:]]

    def state(self) -> Dict[str, Any]:
        return {
            "activity_log": list(self.activity_log[-48:]),
            "last_operation_at": float(self.last_operation_at),
        }

    def load_state(self, data: Dict[str, Any] | None):
        data = dict(data or {})
        self.activity_log = list(data.get("activity_log", []) or [])[-48:]
        self.last_operation_at = float(data.get("last_operation_at", 0.0) or 0.0)
