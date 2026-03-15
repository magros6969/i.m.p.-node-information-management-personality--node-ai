import json
import os
import datetime

STATE_FILE = "hive_streak_state.json"

class Streak:
    def __init__(self):
        self.current_streak = 0
        self.last_day = None
        self.multiplier = 1.0
        self._load()

    def _load(self):
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r") as f:
                data = json.load(f)
                self.__dict__.update(data)

    def save(self):
        with open(STATE_FILE, "w") as f:
            json.dump(self.__dict__, f, indent=2)

    def update(self):
        today = str(datetime.date.today())
        if self.last_day == today:
            return
        if self.last_day is None:
            self.current_streak = 1
        else:
            self.current_streak += 1
        self.last_day = today
        self.multiplier = min(2.0, 1.0 + self.current_streak * 0.1)
