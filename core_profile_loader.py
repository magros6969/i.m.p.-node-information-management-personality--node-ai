import os
import json


class CoreProfileLoader:

    def __init__(self, base_path="assets"):
        self.base_path = base_path
        self.cache = {}

    def load_profile(self, core_name):

        if core_name in self.cache:
            return self.cache[core_name]

        path = os.path.join(
            self.base_path,
            core_name,
            "core_profile.json"
        )

        if not os.path.isfile(path):
            profile = self._default_profile()
            self.cache[core_name] = profile
            return profile

        try:
            with open(path, "r") as f:
                profile = json.load(f)
                self.cache[core_name] = profile
                return profile
        except Exception:
            profile = self._default_profile()
            self.cache[core_name] = profile
            return profile

    def _default_profile(self):
        return {
            "default_eyelid": "open",
            "default_mouth": "neutral",
            "blink_speed": 1.0,
            "pupil_tracking_smoothness": 1.0,
            "asymmetry_bias": 0.0,
            "expression_intensity_multiplier": 1.0
        }
