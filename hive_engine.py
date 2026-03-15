import queue
import threading
import time

from hive_relationship import RelationshipMemory
from hive_progression import Progression
from hive_streak import Streak
from hive_snapshot import build_snapshot
from hive_dialogue import DialogueEngine


class HiveEngine(threading.Thread):
    def __init__(self, update_queue):
        super().__init__(daemon=True)

        self.update_queue = update_queue

        self.relationship = RelationshipMemory()
        self.progression = Progression()
        self.streak = Streak()

        self.dialogue = DialogueEngine(relationship=self.relationship)

        self.global_bias = {
            "Logic": 0.3,
            "Empathy": 0.4,
            "Volatility": 0.3
        }

        self._reflection_event = None
        self._last_snapshot = None
        self.running = True

    def set_core(self, core_name):
        self.dialogue.set_core(core_name)

    def apply_signal(self, category, user_input=""):
        base_xp = 20

        trust_bonus = 1 + self.relationship.trust_index * 0.5
        self.streak.update()

        total_xp = int(base_xp * trust_bonus * self.streak.multiplier)

        self.progression.add_xp(total_xp)
        self.relationship.register_interaction(weight=1.0)

        response, _ = self.dialogue.generate_response(user_input)
        self._reflection_event = response
        return response

    def get_latest_snapshot(self):
        return self._last_snapshot

    def run(self):
        while self.running:
            self.relationship.apply_decay()

            snapshot = build_snapshot(self)

            if self._reflection_event is not None:
                snapshot["reflection"] = self._reflection_event
                self._reflection_event = None

            self._last_snapshot = snapshot

            try:
                self.update_queue.put_nowait(snapshot)
            except queue.Full:
                try:
                    self.update_queue.get_nowait()
                except queue.Empty:
                    pass
                try:
                    self.update_queue.put_nowait(snapshot)
                except queue.Full:
                    pass

            time.sleep(0.1)

    def shutdown(self):
        self.running = False
        self.relationship.save()
        self.progression.save()
        self.streak.save()
