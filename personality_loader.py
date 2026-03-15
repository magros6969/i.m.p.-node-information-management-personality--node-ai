import os
import json


class PersonalityLoader:

    def __init__(self, base_path="assets"):
        self.base_path = base_path
        self.cache = {}

    def load_personality(self, core_name):

        if core_name in self.cache:
            return self.cache[core_name]

        file_path = os.path.join(
            self.base_path,
            core_name,
            "personality.json"
        )

        if not os.path.isfile(file_path):
            self.cache[core_name] = self._default_personality()
            return self.cache[core_name]

        try:
            with open(file_path, "r") as f:
                data = json.load(f)
                self.cache[core_name] = data
                return data
        except Exception:
            self.cache[core_name] = self._default_personality()
            return self.cache[core_name]

    def _default_personality(self):
        return {
            "tone": "neutral",
            "sentence_style": "normal",
            "punctuation": "normal",
            "emotional_bias": "neutral",
            "volatility_bias": 0.3,
            "curiosity_bias": 0.3
        }
