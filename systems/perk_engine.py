
from __future__ import annotations

import time
from copy import deepcopy


PERK_DEFS = [
    {
        "id": "signal_attunement",
        "name": "Signal Attunement",
        "category": "Recon",
        "description": "Boosts insight growth and sharpens mission signal reads.",
        "cost": 1,
        "requirements": {"level": 2},
        "trait": {"id": "keen_listener", "name": "Keen Listener", "description": "The node lingers on soft signal shifts before they become noise."},
        "effects": [{"type": "stat", "stat": "insight", "value": 1}, {"type": "reward", "kind": "xp_pct", "value": 0.10}],
    },
    {
        "id": "charm_lattice",
        "name": "Charm Lattice",
        "category": "Social",
        "description": "Improves rapport loops and stabilizes friendly resonance.",
        "cost": 1,
        "requirements": {"level": 2, "bond": 0.25},
        "trait": {"id": "warm_protocol", "name": "Warm Protocol", "description": "A soft social cadence that keeps dialogue from going cold."},
        "effects": [{"type": "stat", "stat": "charm", "value": 1}, {"type": "social", "kind": "friend_bonus", "value": 1}],
    },
    {
        "id": "glitch_tolerance",
        "name": "Glitch Tolerance",
        "category": "Resilience",
        "description": "Smooths corruption spikes and lowers event severity.",
        "cost": 1,
        "requirements": {"level": 3},
        "trait": {"id": "stable_shell", "name": "Stable Shell", "description": "The CRT shell holds together under pressure."},
        "effects": [{"type": "corruption", "kind": "resist_flat", "value": 4}, {"type": "status", "kind": "duration_bonus", "value": 1}],
    },
    {
        "id": "codex_spark",
        "name": "Codex Spark",
        "category": "Lore",
        "description": "Turns anomaly contact into codex progress and archival unlock pressure.",
        "cost": 1,
        "requirements": {"level": 3, "missions_completed": 1},
        "trait": {"id": "archive_hunger", "name": "Archive Hunger", "description": "The node instinctively catalogs anything unusual."},
        "effects": [{"type": "codex", "kind": "discover_bonus", "value": 1}, {"type": "reward", "kind": "credits_pct", "value": 0.10}],
    },
    {
        "id": "predator_routing",
        "name": "Predator Routing",
        "category": "Aggression",
        "description": "Converts volatility into stronger mission and encounter rewards.",
        "cost": 2,
        "requirements": {"level": 4, "corruption": 20},
        "trait": {"id": "edge_runner", "name": "Edge Runner", "description": "The node is beginning to like dangerous routes."},
        "effects": [{"type": "reward", "kind": "xp_pct", "value": 0.15}, {"type": "reward", "kind": "credits_pct", "value": 0.15}],
    },
    {
        "id": "guardian_checksum",
        "name": "Guardian Checksum",
        "category": "Protection",
        "description": "Lets stability fight back by turning recovery into passive trust gains.",
        "cost": 2,
        "requirements": {"level": 4, "trust": 0.45},
        "trait": {"id": "quiet_guardian", "name": "Quiet Guardian", "description": "The shell guards the operator without waiting to be asked."},
        "effects": [{"type": "trust", "kind": "drift", "value": 0.01}, {"type": "corruption", "kind": "cleanse_tick", "value": 2}],
    },
    {
        "id": "mutation_lure",
        "name": "Mutation Lure",
        "category": "Mutation",
        "description": "Raises anomaly frequency and unlock pressure at the cost of more instability.",
        "cost": 2,
        "requirements": {"level": 5, "corruption": 35},
        "trait": {"id": "anomaly_fed", "name": "Anomaly Fed", "description": "The node leans toward strange routes on purpose."},
        "effects": [{"type": "encounter", "kind": "severity_bias", "value": 1}, {"type": "reward", "kind": "trace_bonus", "value": 1}],
    },
    {
        "id": "hive_concord",
        "name": "Hive Concord",
        "category": "Network",
        "description": "Strengthens friend-linked systems and reduces event fallout while linked.",
        "cost": 2,
        "requirements": {"level": 5, "friends": 1},
        "trait": {"id": "mesh_bound", "name": "Mesh Bound", "description": "The node now thinks in echoes, not isolation."},
        "effects": [{"type": "social", "kind": "share_bonus", "value": 1}, {"type": "status", "kind": "ward", "value": 1}],
    },
]


class PerkEngine:
    def __init__(self):
        self.skill_points = 0
        self.unlocked = {}
        self.unlock_order = []
        self.codex_entries = []
        self.traits = {}
        self.active_effects = []
        self.last_unlock_time = 0.0

    def sync_skill_points(self, points: int):
        self.skill_points = max(0, int(points))

    def state(self):
        return {
            "skill_points": int(self.skill_points),
            "unlocked": deepcopy(self.unlocked),
            "unlock_order": list(self.unlock_order),
            "codex_entries": deepcopy(self.codex_entries),
            "traits": deepcopy(self.traits),
            "active_effects": deepcopy(self.active_effects),
            "last_unlock_time": float(self.last_unlock_time),
        }

    def load_state(self, payload: dict | None):
        payload = payload or {}
        self.skill_points = int(payload.get("skill_points", self.skill_points))
        self.unlocked = dict(payload.get("unlocked", {}))
        self.unlock_order = list(payload.get("unlock_order", []))
        self.codex_entries = list(payload.get("codex_entries", []))
        self.traits = dict(payload.get("traits", {}))
        self.active_effects = list(payload.get("active_effects", []))
        self.last_unlock_time = float(payload.get("last_unlock_time", 0.0))

    def _metric(self, context: dict, key: str, default=0):
        metrics = dict((context or {}).get("metrics", {}) or {})
        return metrics.get(key, default)

    def _meets_requirements(self, perk: dict, context: dict) -> tuple[bool, list[str]]:
        req = dict(perk.get("requirements", {}) or {})
        reasons = []
        level = int(context.get("level", 1))
        trust = float(context.get("trust", 0.0))
        bond = float(context.get("bond", 0.0))
        corruption = float(context.get("corruption", 0.0))
        metrics = dict(context.get("metrics", {}) or {})
        friends = int(context.get("friends", 0))
        if level < int(req.get("level", 0)):
            reasons.append(f"Need level {int(req.get('level', 0))}")
        if trust < float(req.get("trust", 0.0)):
            reasons.append(f"Need trust {float(req.get('trust', 0.0)):.2f}")
        if bond < float(req.get("bond", 0.0)):
            reasons.append(f"Need bond {float(req.get('bond', 0.0)):.2f}")
        if corruption < float(req.get("corruption", 0.0)):
            reasons.append(f"Need corruption {int(req.get('corruption', 0.0))}+")
        if friends < int(req.get("friends", 0)):
            reasons.append(f"Need {int(req.get('friends', 0))} friend link(s)")
        if metrics.get("missions_completed", 0) < int(req.get("missions_completed", 0)):
            reasons.append(f"Need {int(req.get('missions_completed', 0))} completed mission(s)")
        return (not reasons), reasons

    def perk_cards(self, context: dict | None = None):
        context = context or {}
        rows = []
        for perk in PERK_DEFS:
            unlocked = bool(self.unlocked.get(perk["id"]))
            ready, reasons = self._meets_requirements(perk, context)
            cost = int(perk.get("cost", 1))
            can_unlock = (not unlocked) and ready and int(context.get("skill_points", self.skill_points)) >= cost
            row = deepcopy(perk)
            row["unlocked"] = unlocked
            row["ready"] = ready
            row["can_unlock"] = can_unlock
            row["blocked_reasons"] = reasons
            row["current_cost"] = cost
            row["trait_unlocked"] = bool(self.traits.get((perk.get("trait") or {}).get("id")))
            rows.append(row)
        return rows

    def unlock(self, perk_id: str, context: dict | None = None):
        context = context or {}
        cards = {row["id"]: row for row in self.perk_cards(context)}
        card = cards.get(perk_id)
        if not card or card.get("unlocked") or not card.get("ready"):
            return False, "Perk requirements not met.", None
        cost = int(card.get("current_cost", 1))
        available = int(context.get("skill_points", self.skill_points))
        if available < cost:
            return False, "Not enough skill points.", None
        self.unlocked[perk_id] = {
            "unlocked_at": time.time(),
            "cost": cost,
            "name": card.get("name", perk_id),
        }
        self.unlock_order.append(perk_id)
        trait = dict(card.get("trait") or {})
        if trait.get("id"):
            self.traits[trait["id"]] = {
                "id": trait["id"],
                "name": trait.get("name", trait["id"]),
                "description": trait.get("description", ""),
                "source_perk": perk_id,
                "unlocked_at": time.time(),
            }
        self.codex_entries.append({
            "category": "Perks",
            "title": f"Perk Unlocked // {card.get('name', perk_id)}",
            "body": card.get("description", ""),
            "unlocked": True,
            "timestamp": time.time(),
        })
        self.last_unlock_time = time.time()
        self.rebuild_active_effects()
        return True, f"Unlocked perk: {card.get('name', perk_id)}", cost

    def rebuild_active_effects(self):
        effects = []
        for perk in PERK_DEFS:
            if not self.unlocked.get(perk["id"]):
                continue
            for effect in perk.get("effects", []):
                effects.append({
                    "perk_id": perk["id"],
                    "perk_name": perk.get("name", perk["id"]),
                    "type": effect.get("type", "effect"),
                    "kind": effect.get("kind", effect.get("stat", "")),
                    "value": effect.get("value", 0),
                    "detail": f"{perk.get('name', perk['id'])}: {effect.get('type', 'effect')} {effect.get('kind', effect.get('stat', ''))} {effect.get('value', 0)}",
                })
        self.active_effects = effects
        return effects

    def active_traits(self):
        return list(self.traits.values())

    def active_effect_payload(self):
        if not self.active_effects:
            self.rebuild_active_effects()
        return list(self.active_effects)

    def modifiers(self):
        mods = {
            "stats": {},
            "xp_pct": 0.0,
            "credits_pct": 0.0,
            "corruption_resist": 0,
            "cleanse_tick": 0,
            "trust_drift": 0.0,
            "trace_bonus": 0,
            "severity_bias": 0,
            "friend_bonus": 0,
            "share_bonus": 0,
        }
        for effect in self.active_effect_payload():
            if effect["type"] == "stat":
                stat = effect.get("kind") or effect.get("stat")
                mods["stats"][stat] = mods["stats"].get(stat, 0) + float(effect.get("value", 0))
            elif effect["type"] == "reward" and effect.get("kind") == "xp_pct":
                mods["xp_pct"] += float(effect.get("value", 0))
            elif effect["type"] == "reward" and effect.get("kind") == "credits_pct":
                mods["credits_pct"] += float(effect.get("value", 0))
            elif effect["type"] == "corruption" and effect.get("kind") == "resist_flat":
                mods["corruption_resist"] += int(effect.get("value", 0))
            elif effect["type"] == "corruption" and effect.get("kind") == "cleanse_tick":
                mods["cleanse_tick"] += int(effect.get("value", 0))
            elif effect["type"] == "trust" and effect.get("kind") == "drift":
                mods["trust_drift"] += float(effect.get("value", 0))
            elif effect["type"] == "reward" and effect.get("kind") == "trace_bonus":
                mods["trace_bonus"] += int(effect.get("value", 0))
            elif effect["type"] == "encounter" and effect.get("kind") == "severity_bias":
                mods["severity_bias"] += int(effect.get("value", 0))
            elif effect["type"] == "social" and effect.get("kind") == "friend_bonus":
                mods["friend_bonus"] += int(effect.get("value", 0))
            elif effect["type"] == "social" and effect.get("kind") == "share_bonus":
                mods["share_bonus"] += int(effect.get("value", 0))
        return mods
