from __future__ import annotations
import json
import os
import time
from copy import deepcopy

class SaveStateEngine:
    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.meta_path = os.path.join(root_dir, "save_slots_meta.json")
        self.slot_dir = os.path.join(root_dir, "save_slots")
        self.path = os.path.join(root_dir, "save_state.json")
        os.makedirs(self.slot_dir, exist_ok=True)
        self.max_slots = 4
        self.current_slot = 1
        self._load_meta()
        self._sync_active_path()

    def _slot_path(self, slot_num: int):
        slot_num = max(1, min(self.max_slots, int(slot_num)))
        return os.path.join(self.slot_dir, f"slot_{slot_num}.json")

    def _load_meta(self):
        if not os.path.isfile(self.meta_path):
            self.current_slot = 1
            return
        try:
            with open(self.meta_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.current_slot = int(data.get("current_slot", 1))
        except Exception:
            self.current_slot = 1

    def _save_meta(self):
        try:
            with open(self.meta_path, "w", encoding="utf-8") as f:
                json.dump({"current_slot": int(self.current_slot)}, f, indent=2)
        except Exception:
            pass

    def _sync_active_path(self):
        self.path = self._slot_path(self.current_slot)

    def select_slot(self, slot_num: int):
        self.current_slot = max(1, min(self.max_slots, int(slot_num)))
        self._sync_active_path()
        self._save_meta()
        return True

    def slot_exists(self, slot_num: int):
        return os.path.isfile(self._slot_path(slot_num))

    def list_slots(self):
        rows = []
        for slot in range(1, self.max_slots + 1):
            fp = self._slot_path(slot)
            payload = {}
            exists = os.path.isfile(fp)
            modified = 0.0
            if exists:
                try:
                    modified = os.path.getmtime(fp)
                    with open(fp, "r", encoding="utf-8") as f:
                        payload = json.load(f) or {}
                except Exception:
                    payload = {}
            prog = dict(payload.get("progression", {}) or {})
            rows.append({
                "slot": slot,
                "exists": exists,
                "modified_at": modified,
                "level": int(prog.get("level", 1)),
                "xp": int(prog.get("xp", 0)),
                "core": ((dict(payload.get("personality", {}) or {})).get("active_core") or "Scientist"),
                "active": slot == int(self.current_slot),
            })
        return rows

    def load(self) -> dict:
        self._sync_active_path()
        if not os.path.isfile(self.path):
            return {}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def save(self, payload: dict) -> bool:
        self._sync_active_path()
        try:
            data = deepcopy(payload or {})
            data["saved_at"] = time.time()
            data["slot"] = int(self.current_slot)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, self.path)
            return True
        except Exception:
            return False

    def save_to_slot(self, slot_num: int, payload: dict) -> bool:
        old = self.current_slot
        try:
            self.select_slot(slot_num)
            return self.save(payload)
        finally:
            self.select_slot(old)

    def load_slot(self, slot_num: int) -> dict:
        fp = self._slot_path(slot_num)
        if not os.path.isfile(fp):
            return {}
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def reset_slot(self, slot_num: int) -> bool:
        fp = self._slot_path(slot_num)
        try:
            if os.path.isfile(fp):
                os.remove(fp)
            return True
        except Exception:
            return False

    def reset_current(self) -> bool:
        return self.reset_slot(self.current_slot)
