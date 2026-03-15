import json
import os
import time

STATE_FILE = "hive_relationship_state.json"


class RelationshipMemory:
    def __init__(self):
        self.trust_index = 0.5
        self.bond_meter = 0.3
        self.relationship_intensity = 0.3

        self._last_update = time.time()

        # Decay tuning (very slow – production safe)
        self._trust_decay_rate = 0.000015
        self._bond_decay_rate = 0.000008
        self._intensity_drift_rate = 0.00005
        self._intensity_baseline = 0.3

        self._load()

    # --------------------------------------------------
    # Persistence
    # --------------------------------------------------

    def _load(self):
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r") as f:
                data = json.load(f)
                self.trust_index = data.get("trust_index", self.trust_index)
                self.bond_meter = data.get("bond_meter", self.bond_meter)
                self.relationship_intensity = data.get(
                    "relationship_intensity",
                    self.relationship_intensity
                )

    def save(self):
        with open(STATE_FILE, "w") as f:
            json.dump({
                "trust_index": self.trust_index,
                "bond_meter": self.bond_meter,
                "relationship_intensity": self.relationship_intensity
            }, f, indent=2)

    # --------------------------------------------------
    # Tier Mapping
    # --------------------------------------------------

    def trust_tier(self):
        if self.trust_index < 0.25:
            return "suspicious"
        elif self.trust_index < 0.5:
            return "guarded"
        elif self.trust_index < 0.75:
            return "warm"
        return "intimate"

    def bond_tier(self):
        if self.bond_meter < 0.3:
            return "detached"
        elif self.bond_meter < 0.6:
            return "attached"
        return "deep"

    def intensity_band(self):
        if self.relationship_intensity < 0.4:
            return "calm"
        elif self.relationship_intensity < 0.7:
            return "engaged"
        return "charged"

    # --------------------------------------------------
    # Decay Loop (called every engine tick)
    # --------------------------------------------------

    def apply_decay(self):
        now = time.time()
        delta = now - self._last_update
        self._last_update = now

        self.trust_index = max(
            0.0,
            self.trust_index - self._trust_decay_rate * delta
        )

        self.bond_meter = max(
            0.0,
            self.bond_meter - self._bond_decay_rate * delta
        )

        # Intensity drifts toward baseline
        drift = self._intensity_baseline - self.relationship_intensity
        self.relationship_intensity += drift * self._intensity_drift_rate * delta

    # --------------------------------------------------
    # Interaction / Repair Model
    # --------------------------------------------------

    def register_interaction(self, weight=1.0):
        trust_delta = 0.02 * weight
        bond_delta = 0.01 * weight
        intensity_delta = 0.02 * weight

        # Fracture dampening
        if self.trust_index < 0.2:
            trust_delta *= 0.5

        self.trust_index = min(1.0, self.trust_index + trust_delta)
        self.bond_meter = min(1.0, self.bond_meter + bond_delta)
        self.relationship_intensity = min(
            1.0,
            self.relationship_intensity + intensity_delta
        )
