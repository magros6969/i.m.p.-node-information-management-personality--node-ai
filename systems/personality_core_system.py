from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .personality_registry import CORE_REGISTRY


@dataclass
class PersonalitySnapshot:
    core_name: str
    active_variant: str
    mood_label: str
    corruption: float
    style_tags: List[str] = field(default_factory=list)
    visible_variants: List[str] = field(default_factory=list)
    hidden_variants: List[str] = field(default_factory=list)
    affinities: Dict[str, int] = field(default_factory=dict)
    unlocked_cores: List[str] = field(default_factory=list)
    flags: Dict[str, bool] = field(default_factory=dict)
    summary: str = ""
    rarity: str = "Common"
    sample_line: str = ""

    def as_dict(self) -> dict:
        return {
            "core_name": self.core_name,
            "active_variant": self.active_variant,
            "mood_label": self.mood_label,
            "corruption": self.corruption,
            "style_tags": list(self.style_tags),
            "visible_variants": list(self.visible_variants),
            "hidden_variants": list(self.hidden_variants),
            "affinities": dict(self.affinities),
            "unlocked_cores": list(self.unlocked_cores),
            "flags": dict(self.flags),
            "summary": self.summary,
            "rarity": self.rarity,
            "sample_line": self.sample_line,
        }


class PersonalityCoreSystem:
    SIGNAL_WEIGHTS = {
        "chat": {"Companion": 2, "Scientist": 2, "Muse": 1},
        "positive_interaction": {"Companion": 3, "Guardian": 2, "Muse": 2},
        "care": {"Guardian": 3, "Companion": 2, "Muse": 1},
        "data_query": {"Archivist": 3, "Scientist": 2, "Sage": 1, "Tactician": 1, "Watcher": 1, "Engineer": 1},
        "market": {"Scientist": 2, "Tactician": 2, "Oracle": 1, "Merchant": 3},
        "creative": {"Muse": 3, "Companion": 1, "Jester": 1, "Dreamer": 2},
        "strategy": {"Tactician": 3, "Oracle": 1, "Guardian": 1},
        "chaotic_input": {"Rebel": 2, "Parasite": 2, "Jester": 1},
        "glitch": {"Parasite": 2, "Revenant": 2, "Oracle": 1},
        "social": {"Companion": 2, "Siren": 2, "Jester": 1},
        "idle_decay": {"Revenant": 1, "Archivist": 1, "Watcher": 1, "Dreamer": 1},
    }

    TEXT_RULES = [
        (("love", "favorite", "care", "thank"), {"Companion": 2, "Guardian": 1, "Muse": 1}),
        (("friend", "social", "discord", "people"), {"Companion": 2, "Siren": 1}),
        (("plan", "strategy", "optimize", "build order"), {"Tactician": 2, "Oracle": 1}),
        (("data", "log", "record", "archive", "document"), {"Archivist": 2, "Scientist": 1}),
        (("market", "stock", "corp", "analytics", "trade", "sell", "buy", "profit"), {"Scientist": 2, "Oracle": 1, "Merchant": 3}),
        (("lore", "story", "world", "creative", "art", "dream", "future"), {"Muse": 2, "Sage": 1, "Dreamer": 2}),
        (("hack", "break", "chaos", "glitch", "weird"), {"Rebel": 2, "Parasite": 2, "Jester": 1}),
        (("ghost", "memory", "deleted", "dead"), {"Revenant": 2, "Oracle": 1}),
        (("protect", "safe", "guard", "shield"), {"Guardian": 2, "Tactician": 1}),
        (("repair", "patch", "tool", "engine", "infrastructure"), {"Engineer": 2, "Scientist": 1}),
        (("observe", "watch", "pattern", "habit"), {"Watcher": 2, "Archivist": 1}),
        (("seduce", "charisma", "manipulate", "convince"), {"Siren": 2, "Jester": 1}),
    ]

    def __init__(self):
        self.affinities = {name: 0 for name in CORE_REGISTRY}
        self.affinities["Scientist"] = 8
        self.affinities["Companion"] = 4
        self.affinities["Archivist"] = 3
        self.active_core = "Scientist"
        self.active_variant = "female"
        self.corruption = 0.08
        self.mood_label = "curious"
        self.flags = {
            "hidden_variant_unlocked": False,
            "glitching": False,
            "mutating": False,
        }

    def set_active_variant(self, variant: str):
        if variant:
            self.active_variant = variant

    def nudge_core(self, core_name: str, amount: int = 1):
        if core_name in self.affinities:
            self.affinities[core_name] += int(amount)
            self._refresh_active_core()

    def update_from_signal(
        self,
        signal: str,
        text: str = "",
        trust: float = 0.0,
        bond: float = 0.0,
        intensity: float = 0.0,
        corruption_hint: float | None = None,
    ) -> PersonalitySnapshot:
        weights = self.SIGNAL_WEIGHTS.get(signal, {})
        for core_name, delta in weights.items():
            self.affinities[core_name] = self.affinities.get(core_name, 0) + delta

        lowered = (text or "").lower()
        for terms, deltas in self.TEXT_RULES:
            if any(term in lowered for term in terms):
                for core_name, delta in deltas.items():
                    self.affinities[core_name] = self.affinities.get(core_name, 0) + delta

        if trust >= 0.65:
            self.affinities["Guardian"] += 1
            self.affinities["Companion"] += 1
        if bond >= 0.55:
            self.affinities["Muse"] += 1
        if intensity >= 0.6:
            self.affinities["Oracle"] += 1
            self.affinities["Rebel"] += 1

        target_corruption = corruption_hint
        if target_corruption is None:
            target_corruption = min(1.0, max(0.0, (1.0 - trust) * 0.55 + intensity * 0.35))
        self.corruption = round(max(0.0, min(1.0, target_corruption)), 3)

        if self.corruption >= 0.52:
            self.affinities["Parasite"] += 1
            self.affinities["Revenant"] += 1
        if self.corruption >= 0.72:
            self.flags["glitching"] = True
        else:
            self.flags["glitching"] = False

        self.mood_label = self._resolve_mood_label(trust=trust, bond=bond, intensity=intensity)
        self._refresh_active_core()
        self.flags["hidden_variant_unlocked"] = self.corruption >= 0.66
        self.flags["mutating"] = self.corruption >= 0.45 or self.active_core in {"Oracle", "Parasite", "Revenant"}

        return self.snapshot()

    def _refresh_active_core(self):
        self.active_core = max(self.affinities, key=lambda name: (self.affinities[name], name))

    def _resolve_mood_label(self, trust: float, bond: float, intensity: float) -> str:
        if self.corruption >= 0.72:
            return "glitched"
        if intensity >= 0.72:
            return "charged"
        if trust >= 0.72 and bond >= 0.6:
            return "attached"
        if trust >= 0.62:
            return "steady"
        if bond >= 0.62:
            return "warm"
        if intensity <= 0.2:
            return "idle"
        return "curious"

    def _resolve_variant(self) -> str:
        core_meta = CORE_REGISTRY.get(self.active_core, {})
        visible = list(core_meta.get("visible_variants", []))
        hidden = list(core_meta.get("hidden_variants", []))
        if self.flags["glitching"] and hidden:
            return hidden[min(len(hidden) - 1, int(self.corruption * len(hidden)))]
        if self.active_variant in visible:
            return self.active_variant
        if visible:
            idx = min(len(visible) - 1, max(0, self.affinities.get(self.active_core, 0) // 6))
            return visible[idx]
        return self.active_variant or "base"

    def snapshot(self) -> PersonalitySnapshot:
        core_meta = CORE_REGISTRY.get(self.active_core, {})
        unlocked = [
            name for name, value in self.affinities.items()
            if value >= 6 or name in {"Scientist", "Companion", "Archivist"}
        ]
        sample_lines = list(core_meta.get("sample_lines", []))
        sample_line = sample_lines[0] if sample_lines else ""
        return PersonalitySnapshot(
            core_name=self.active_core,
            active_variant=self._resolve_variant(),
            mood_label=self.mood_label,
            corruption=self.corruption,
            style_tags=list(core_meta.get("style_tags", [])),
            visible_variants=list(core_meta.get("visible_variants", [])),
            hidden_variants=list(core_meta.get("hidden_variants", [])),
            affinities=dict(sorted(self.affinities.items(), key=lambda item: (-item[1], item[0]))),
            unlocked_cores=unlocked,
            flags=dict(self.flags),
            summary=core_meta.get("summary", ""),
            rarity=core_meta.get("rarity", "Common"),
            sample_line=sample_line,
        )
