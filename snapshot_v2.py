from dataclasses import dataclass, field
from typing import Dict, List, Any


def _default_market():
    return {
        "tickers": [],
        "prices": {},
        "history": {},
        "portfolio": {},
        "cash": 0.0,
        "pnl": 0.0,
        "selected": None,
        "corp_cards": [],
        "holdings": [],
        "news": "",
    }


def _default_logs():
    return {"system": [], "events": [], "chat": [], "errors": []}


@dataclass(frozen=True)
class SnapshotV2:
    time: float = 0.0
    level: int = 1
    xp: int = 0
    xp_to_next: int = 100
    credits: int = 0
    data_points: int = 0
    core_id: str = "Scientist"
    core_rarity: str = "Common"
    active_variant: str = "female"
    personality_card: Dict[str, Any] = field(default_factory=dict)
    personality_state: Dict[str, Any] = field(default_factory=dict)
    encounter: Dict[str, Any] = field(default_factory=dict)
    unlock_metrics: Dict[str, Any] = field(default_factory=dict)
    core_library: List[Dict[str, Any]] = field(default_factory=list)
    mood: Dict[str, float] = field(default_factory=lambda: {"joy": 0.5, "anger": 0.0, "fear": 0.0, "curiosity": 0.5})
    corruption: int = 0
    trust: float = 0.0
    bond: float = 0.0
    intensity: float = 0.0
    streak: int = 0
    streak_multiplier: float = 1.0
    reflection: str = ""
    global_bias: Dict[str, float] = field(default_factory=dict)
    status_effects: List[Dict[str, Any]] = field(default_factory=list)
    stats: Dict[str, float] = field(default_factory=dict)
    skills: List[Dict[str, Any]] = field(default_factory=list)
    skill_points: int = 0
    shop_inventory: List[Any] = field(default_factory=lambda: [None] * 6)
    inventory_slots: List[Any] = field(default_factory=lambda: [None] * 24)
    inventory_compare: List[Any] = field(default_factory=list)
    shop_compare: List[Any] = field(default_factory=list)
    equipped: Dict[str, Any] = field(default_factory=lambda: {"Head": None, "Body": None, "Hands": None, "Tool": None, "Charm": None})
    market: Dict[str, Any] = field(default_factory=_default_market)
    lore_entries: List[Dict[str, Any]] = field(default_factory=list)
    achievements: List[Dict[str, Any]] = field(default_factory=list)
    social: Dict[str, Any] = field(default_factory=dict)
    assets: Dict[str, Any] = field(default_factory=dict)
    connectors: Dict[str, Any] = field(default_factory=dict)
    pet: Dict[str, Any] = field(default_factory=dict)
    activity: Dict[str, Any] = field(default_factory=dict)
    save_state: Dict[str, Any] = field(default_factory=dict)
    logs: Dict[str, Any] = field(default_factory=_default_logs)
    ui_hints: Dict[str, Any] = field(default_factory=dict)
    traits: List[Dict[str, Any]] = field(default_factory=list)
    perks: List[Dict[str, Any]] = field(default_factory=list)
    corruption_events: List[Dict[str, Any]] = field(default_factory=list)
    active_effects: List[Dict[str, Any]] = field(default_factory=list)
    codex_progress: Dict[str, Any] = field(default_factory=dict)
    codex_categories: List[Dict[str, Any]] = field(default_factory=list)
    encounter_archive: List[Dict[str, Any]] = field(default_factory=list)
    faction_ops: List[Dict[str, Any]] = field(default_factory=list)
    faction_history: List[Dict[str, Any]] = field(default_factory=list)
