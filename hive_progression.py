import json
import os

STATE_FILE = "hive_progression_state.json"

class Progression:
    def __init__(self):
        self.level = 1
        self.xp = 0
        self._load()

    def _load(self):
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r") as f:
                data = json.load(f)
                self.__dict__.update(data)

    def save(self):
        with open(STATE_FILE, "w") as f:
            json.dump(self.__dict__, f, indent=2)

    def add_xp(self, amount):
        self.xp += amount
        while self.xp >= self._xp_threshold():
            self.xp -= self._xp_threshold()
            self.level += 1

    def _xp_threshold(self):
        return 100 + (self.level - 1) * 50
