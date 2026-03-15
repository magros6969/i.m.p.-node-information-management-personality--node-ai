import os
import json
import random
from collections import deque


class DialogueEngine:

    def __init__(self, relationship=None, base_path="dialogue_packs"):
        self.relationship = relationship
        self.base_path = base_path

        self.active_core = "Neutral"
        self.dialogue_cache = {}

        self.memory = deque(maxlen=5)

        self.core_bias_profiles = {
            "Neutral": {
                "aggression_mult": 1.0,
                "warmth_mult": 1.0,
                "intensity_mult": 1.0,
                "fracture_mult": 1.0
            },
            "Kind": {
                "aggression_mult": 0.6,
                "warmth_mult": 1.4,
                "intensity_mult": 0.8,
                "fracture_mult": 0.5
            },
            "Manic": {
                "aggression_mult": 1.5,
                "warmth_mult": 0.8,
                "intensity_mult": 1.6,
                "fracture_mult": 1.5
            },
            "Gamer": {
                "aggression_mult": 1.2,
                "warmth_mult": 0.9,
                "intensity_mult": 1.3,
                "fracture_mult": 1.0
            }
        }

        self._ensure_default_pack()
        self._load_core_pack(self.active_core)

    # --------------------------------------------------
    # Ensure Neutral Exists
    # --------------------------------------------------

    def _ensure_default_pack(self):
        neutral_path = os.path.join(self.base_path, "Neutral")

        if not os.path.exists(neutral_path):
            os.makedirs(neutral_path, exist_ok=True)

            default_pack = [
                {
                    "text": "Tell me more.",
                    "min_trust": 0.0,
                    "min_bond": 0.0,
                    "tone": "neutral",
                    "intensity_bias": 0.2
                }
            ]

            with open(os.path.join(neutral_path, "base.json"), "w", encoding="utf-8") as f:
                json.dump(default_pack, f, indent=2)

    # --------------------------------------------------
    # Core Switching
    # --------------------------------------------------

    def set_core(self, core_name):
        self.active_core = core_name
        self._load_core_pack(core_name)

    # --------------------------------------------------
    # Pack Loading
    # --------------------------------------------------

    def _load_core_pack(self, core_name):
        self.dialogue_cache = {}

        core_folder = os.path.join(self.base_path, core_name)

        if not os.path.exists(core_folder):
            core_folder = os.path.join(self.base_path, "Neutral")

        for file in os.listdir(core_folder):
            if file.endswith(".json"):
                intent = file.replace(".json", "")
                path = os.path.join(core_folder, file)

                with open(path, "r", encoding="utf-8") as f:
                    self.dialogue_cache[intent] = json.load(f)

        if "base" not in self.dialogue_cache:
            self.dialogue_cache["base"] = [
                {
                    "text": "Go on.",
                    "min_trust": 0.0,
                    "min_bond": 0.0,
                    "tone": "neutral",
                    "intensity_bias": 0.2
                }
            ]

    # --------------------------------------------------
    # Generate Response (SAFE VERSION)
    # --------------------------------------------------

    def generate_response(self, user_input: str):

        intent = self._detect_intent(user_input)

        pool = self.dialogue_cache.get(intent)
        if not pool:
            pool = self.dialogue_cache.get("base", [])

        if not pool:
            return "...", {"intent": intent}

        trust = self.relationship.trust_index
        bond = self.relationship.bond_meter
        intensity = self.relationship.relationship_intensity

        profile = self.core_bias_profiles.get(
            self.active_core,
            self.core_bias_profiles["Neutral"]
        )

        candidates = [
            d for d in pool
            if trust >= d["min_trust"]
            and bond >= d["min_bond"]
        ]

        if not candidates:
            candidates = pool

        # Remove recently used lines
        filtered = [d for d in candidates if d["text"] not in self.memory]

        if not filtered:
            filtered = candidates  # Allow reuse if all exhausted

        weights = []

        for d in filtered:
            bias = d["intensity_bias"]
            weight = 1.0 + (1.0 - abs(intensity - bias))

            weight *= profile["intensity_mult"]

            if d["tone"] in ["charged", "aggressive"]:
                weight *= profile["aggression_mult"]

            if d["tone"] in ["comfort", "affectionate", "gentle"]:
                weight *= profile["warmth_mult"]

            if trust < 0.15:
                weight *= profile["fracture_mult"]

            weights.append(weight)

        selected = random.choices(filtered, weights=weights, k=1)[0]

        self.memory.append(selected["text"])

        meta = {
            "intent": intent,
            "core": self.active_core,
            "trust": trust,
            "bond": bond,
            "intensity": intensity
        }

        return selected["text"], meta

    # --------------------------------------------------
    # Intent Detection
    # --------------------------------------------------

    def _detect_intent(self, text: str) -> str:
        text = text.lower()

        if any(w in text for w in ["love", "cute", "hot", "beautiful", "sexy"]):
            return "flirty"

        if any(w in text for w in ["sad", "hurt", "tired", "alone"]):
            return "comfort"

        if any(w in text for w in ["danger", "risk", "threat", "attack"]):
            return "warning"

        if any(w in text for w in ["fight", "challenge", "power"]):
            return "aggressive"

        if any(w in text for w in ["why", "how", "what", "explain"]):
            return "curious"

        return "base"
