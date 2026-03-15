
from __future__ import annotations

import json
import os
import random
import string
import time
from copy import deepcopy
from datetime import datetime


class SocialEngine:
    DEFAULT_PRIVACY = {
        "share_core": True,
        "share_pet": True,
        "share_stats": False,
        "share_notes": True,
        "allow_mood_sync": True,
        "auto_accept_packets": True,
    }

    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.path = os.path.join(root_dir, "social_state.json")
        self.friend_code = self._make_code()
        self.friends = []
        self.activity = ["Network shell initialized."]
        self.packet_log = []
        self.privacy = deepcopy(self.DEFAULT_PRIVACY)
        self.last_sync_at = 0.0
        self.load()
        if not self.friends:
            self.friends = [
                {
                    "code": "IMP-NYX0001",
                    "name": "Nyx",
                    "status": "Online",
                    "core": "Scientist",
                    "variant": "female",
                    "mood": "curious",
                    "link_strength": 0.72,
                    "bond": 0.41,
                    "last_seen": time.time(),
                    "permissions": {"shared_core": True, "shared_pet": True, "shared_stats": False},
                    "notes": "Legacy calibration node.",
                },
                {
                    "code": "IMP-ECHO88",
                    "name": "Echo",
                    "status": "Idle",
                    "core": "Companion",
                    "variant": "female",
                    "mood": "calm",
                    "link_strength": 0.51,
                    "bond": 0.33,
                    "last_seen": time.time(),
                    "permissions": {"shared_core": True, "shared_pet": False, "shared_stats": False},
                    "notes": "Low-noise relay partner.",
                },
            ]
            self.save()

    def _make_code(self):
        return "IMP-" + "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(8))

    def _trim(self):
        self.activity = list(self.activity)[-80:] or ["Network shell initialized."]
        self.packet_log = list(self.packet_log)[-80:]

    def _find_friend(self, code: str):
        code = (code or "").strip().upper()
        for friend in self.friends:
            if str(friend.get("code", "")).upper() == code:
                return friend
        return None

    def load(self):
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                self.friend_code = data.get("friend_code", self.friend_code) or self.friend_code
                self.friends = list(data.get("friends", self.friends))
                self.activity = list(data.get("activity", self.activity))[-80:] or self.activity
                self.packet_log = list(data.get("packet_log", self.packet_log))[-80:]
                privacy = dict(data.get("privacy", {}) or {})
                self.privacy.update({k: bool(v) for k, v in privacy.items() if k in self.DEFAULT_PRIVACY})
                self.last_sync_at = float(data.get("last_sync_at", self.last_sync_at or 0.0))
        except Exception:
            return

    def save(self):
        self._trim()
        data = {
            "friend_code": self.friend_code,
            "friends": self.friends,
            "activity": self.activity[-80:],
            "packet_log": self.packet_log[-80:],
            "privacy": self.privacy,
            "last_sync_at": float(self.last_sync_at or 0.0),
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def state(self):
        self._trim()
        return {
            "friend_code": self.friend_code,
            "friends": deepcopy(self.friends),
            "activity": deepcopy(self.activity[-80:]),
            "packet_log": deepcopy(self.packet_log[-80:]),
            "privacy": deepcopy(self.privacy),
            "last_sync_at": float(self.last_sync_at or 0.0),
        }

    def apply_state(self, payload: dict):
        payload = payload or {}
        self.friend_code = payload.get("friend_code", self.friend_code) or self.friend_code
        self.friends = list(payload.get("friends", self.friends))
        self.activity = list(payload.get("activity", self.activity))[-80:] or self.activity
        self.packet_log = list(payload.get("packet_log", self.packet_log))[-80:]
        self.last_sync_at = float(payload.get("last_sync_at", self.last_sync_at or 0.0))
        privacy = dict(payload.get("privacy", {}) or {})
        if privacy:
            self.privacy.update({k: bool(v) for k, v in privacy.items() if k in self.DEFAULT_PRIVACY})
        self.save()

    def set_privacy(self, key: str, enabled: bool):
        key = (key or "").strip()
        if key not in self.DEFAULT_PRIVACY:
            return False
        self.privacy[key] = bool(enabled)
        self.activity.append(f"Privacy updated: {key} -> {'on' if enabled else 'off'}.")
        self.save()
        return True

    def add_friend_code(self, code: str):
        code = (code or "").strip().upper()
        if not code:
            return False, "No code entered."
        if code == self.friend_code:
            return False, "You cannot link your own node code."
        if any(str(f.get("code", "")).upper() == code for f in self.friends):
            return False, f"{code} is already linked."
        name = f"Node-{len(self.friends)+1:02d}"
        self.friends.append(
            {
                "code": code,
                "name": name,
                "status": "Linked",
                "core": "Scientist",
                "variant": "female" if len(self.friends) % 2 == 0 else "male",
                "mood": "observing",
                "link_strength": 0.25,
                "bond": 0.10,
                "last_seen": time.time(),
                "permissions": {"shared_core": False, "shared_pet": False, "shared_stats": False},
                "notes": "Handshake established. Packet learning scaffold ready.",
            }
        )
        self.activity.append(f"Handshake accepted for {code}.")
        self.save()
        return True, f"Linked {code}."

    def _filtered_payload(self, payload: dict) -> dict:
        payload = dict(payload or {})
        filtered = {
            "core": payload.get("core"),
            "variant": payload.get("variant"),
            "friend_code": self.friend_code,
            "notes": payload.get("notes", ""),
        }
        permissions = {
            "shared_core": bool(self.privacy.get("share_core", True)),
            "shared_pet": bool(self.privacy.get("share_pet", True)),
            "shared_stats": bool(self.privacy.get("share_stats", False)),
            "shared_notes": bool(self.privacy.get("share_notes", True)),
        }
        if not permissions["shared_core"]:
            filtered.pop("core", None)
            filtered.pop("variant", None)
        if permissions["shared_pet"] and "pet" in payload:
            filtered["pet"] = payload.get("pet")
        if permissions["shared_stats"]:
            filtered["level"] = int(payload.get("level", 1) or 1)
            filtered["xp"] = int(payload.get("xp", 0) or 0)
            if "mood" in payload:
                filtered["mood"] = payload.get("mood")
        if not permissions["shared_notes"]:
            filtered["notes"] = ""
        filtered["permissions"] = permissions
        return filtered

    def export_packet(self, payload: dict) -> str:
        export_dir = os.path.join(self.root_dir, "exports")
        os.makedirs(export_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(export_dir, f"imp_packet_{ts}.json")
        packet_payload = self._filtered_payload(payload)
        packet = {
            "version": 2,
            "packet_type": "social_sync",
            "generated_at": time.time(),
            "source_friend_code": self.friend_code,
            "privacy": deepcopy(self.privacy),
            "payload": packet_payload,
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(packet, f, indent=2)
        self.packet_log.append(
            {
                "kind": "export",
                "title": os.path.basename(path),
                "code": self.friend_code,
                "timestamp": time.time(),
                "detail": f"Exported packet with core={'yes' if packet_payload.get('core') else 'no'}, pet={'yes' if packet_payload.get('pet') else 'no'}, stats={'yes' if 'level' in packet_payload else 'no'}.",
            }
        )
        self.activity.append(f"Exported packet {os.path.basename(path)}")
        self._trim()
        self.save()
        return path

    def import_packet(self, path: str):
        path = os.path.abspath(path or "")
        if not path or not os.path.isfile(path):
            return False, "Packet file not found.", None
        try:
            with open(path, "r", encoding="utf-8") as f:
                packet = json.load(f)
        except Exception as exc:
            return False, f"Packet read failed: {exc}", None

        if not isinstance(packet, dict):
            return False, "Packet format invalid.", None

        source_code = str(packet.get("source_friend_code", "") or "").strip().upper()
        payload = dict(packet.get("payload", {}) or {})
        permissions = dict(payload.get("permissions", {}) or {})
        if not source_code:
            return False, "Packet missing source code.", None
        if source_code == self.friend_code:
            return False, "Cannot import your own packet.", None

        friend = self._find_friend(source_code)
        created = False
        if friend is None:
            friend = {
                "code": source_code,
                "name": payload.get("name") or f"Node-{len(self.friends)+1:02d}",
                "status": "Synced",
                "core": "Unknown",
                "variant": "unknown",
                "mood": "unknown",
                "link_strength": 0.20,
                "bond": 0.10,
                "last_seen": time.time(),
                "permissions": {"shared_core": False, "shared_pet": False, "shared_stats": False},
                "notes": "Imported from external packet.",
            }
            self.friends.append(friend)
            created = True

        if permissions.get("shared_core") and payload.get("core"):
            friend["core"] = payload.get("core", friend.get("core", "Unknown"))
            friend["variant"] = payload.get("variant", friend.get("variant", "unknown"))
        if permissions.get("shared_stats"):
            friend["level"] = int(payload.get("level", friend.get("level", 1)) or 1)
            friend["xp"] = int(payload.get("xp", friend.get("xp", 0)) or 0)
            if payload.get("mood"):
                friend["mood"] = str(payload.get("mood"))
        if permissions.get("shared_pet") and isinstance(payload.get("pet"), dict):
            pet = payload.get("pet") or {}
            friend["pet_name"] = pet.get("name", "")
            friend["pet_mood"] = pet.get("mood", "")
        note_text = str(payload.get("notes", "") or "").strip()
        if note_text:
            friend["notes"] = note_text
        friend["permissions"] = {
            "shared_core": bool(permissions.get("shared_core")),
            "shared_pet": bool(permissions.get("shared_pet")),
            "shared_stats": bool(permissions.get("shared_stats")),
        }
        friend["status"] = "Synced"
        friend["last_seen"] = time.time()
        friend["link_strength"] = round(min(1.0, float(friend.get("link_strength", 0.2)) + 0.08), 2)
        friend["bond"] = round(min(1.0, float(friend.get("bond", 0.1)) + 0.05), 2)
        self.last_sync_at = time.time()

        self.packet_log.append(
            {
                "kind": "import",
                "title": os.path.basename(path),
                "code": source_code,
                "timestamp": time.time(),
                "detail": f"Imported packet from {source_code}. Shared core={bool(permissions.get('shared_core'))}, pet={bool(permissions.get('shared_pet'))}, stats={bool(permissions.get('shared_stats'))}.",
            }
        )
        self.activity.append(
            f"{'Handshake established' if created else 'Handshake refreshed'} with {source_code}. Packet applied to social memory."
        )
        self._trim()
        self.save()
        result = {
            "code": source_code,
            "created": created,
            "friend": deepcopy(friend),
            "payload": payload,
            "permissions": permissions,
        }
        return True, f"Imported packet from {source_code}.", result

    def simulate_exchange(self):
        if not self.friends:
            return None
        friend = random.choice(self.friends)
        event = random.choice(
            [
                f"{friend['name']} shared a rumor about a market anomaly.",
                f"{friend['name']} echoed a mood drift into your node shell.",
                f"{friend['name']} transmitted a lore fragment from an older relay.",
                f"{friend['name']} nudged a familiar-care routine across the hive link.",
            ]
        )
        friend["last_seen"] = time.time()
        friend["status"] = "Active"
        friend["link_strength"] = round(min(1.0, float(friend.get("link_strength", 0.2)) + 0.01), 2)
        self.last_sync_at = time.time()
        self.activity.append(event)
        self._trim()
        self.save()
        return event

    def summary(self):
        shared_modes = [
            key.replace("share_", "").replace("allow_", "").replace("_", " ")
            for key, enabled in self.privacy.items()
            if enabled
        ]
        return {
            "friend_code": self.friend_code,
            "friends": deepcopy(self.friends),
            "activity": deepcopy(self.activity[-24:]),
            "packet_log": deepcopy(self.packet_log[-24:]),
            "privacy": deepcopy(self.privacy),
            "last_sync_at": float(self.last_sync_at or 0.0),
            "sync_summary": {
                "friend_count": len(self.friends),
                "shared_modes": shared_modes,
                "last_sync_at": float(self.last_sync_at or 0.0),
            },
        }
