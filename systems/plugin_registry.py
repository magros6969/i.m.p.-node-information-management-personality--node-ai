from __future__ import annotations

import json
import os
import time
from typing import Any


class PluginRegistry:
    def __init__(self, root_dir: str = "."):
        self.root_dir = os.path.abspath(root_dir)
        self.plugin_dir = os.path.join(self.root_dir, "plugins")
        self.state_path = os.path.join(self.root_dir, "plugin_registry_state.json")
        self.plugins: list[dict[str, Any]] = []
        self.state: dict[str, Any] = {
            "enabled": True,
            "loaded_at": 0.0,
            "last_status": "Plugin registry idle.",
        }
        self._load_state()
        self.reload()

    def _load_state(self):
        if not os.path.isfile(self.state_path):
            return
        try:
            with open(self.state_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self.state.update(data)
        except Exception:
            pass

    def _save_state(self):
        payload = dict(self.state)
        with open(self.state_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

    def reload(self) -> tuple[bool, str]:
        os.makedirs(self.plugin_dir, exist_ok=True)
        loaded: list[dict[str, Any]] = []
        for name in sorted(os.listdir(self.plugin_dir)):
            if not name.lower().endswith(".json"):
                continue
            path = os.path.join(self.plugin_dir, name)
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, dict):
                    data.setdefault("name", os.path.splitext(name)[0])
                    data.setdefault("enabled", True)
                    data["_path"] = path
                    loaded.append(data)
            except Exception:
                continue
        self.plugins = loaded
        self.state["loaded_at"] = time.time()
        self.state["last_status"] = f"Loaded {len(loaded)} plugin(s)."
        self._save_state()
        return True, self.state["last_status"]

    def list_plugins(self) -> list[dict[str, Any]]:
        return [dict(p) for p in self.plugins]

    def set_enabled(self, name: str, enabled: bool) -> tuple[bool, str]:
        for plugin in self.plugins:
            if plugin.get("name", "").lower() == (name or "").strip().lower():
                plugin["enabled"] = bool(enabled)
                try:
                    if plugin.get("_path"):
                        payload = {k: v for k, v in plugin.items() if not str(k).startswith("_")}
                        with open(plugin["_path"], "w", encoding="utf-8") as handle:
                            json.dump(payload, handle, indent=2)
                except Exception:
                    pass
                self.state["last_status"] = f"Plugin {plugin.get('name')} {'enabled' if enabled else 'disabled'}."
                self._save_state()
                return True, self.state["last_status"]
        return False, f"No plugin named '{name}'."

    def state_payload(self) -> dict[str, Any]:
        return {
            "enabled": bool(self.state.get("enabled", True)),
            "loaded_at": float(self.state.get("loaded_at", 0.0)),
            "last_status": self.state.get("last_status", ""),
            "plugins": self.list_plugins(),
        }

    def load_state(self, data: dict[str, Any] | None):
        if not isinstance(data, dict):
            return
        self.state.update({k: v for k, v in data.items() if k in {"enabled", "loaded_at", "last_status"}})
        self.reload()

    def run_plugin(self, name: str, repo_entries: list[dict[str, Any]] | None = None) -> tuple[bool, str]:
        for plugin in self.plugins:
            if plugin.get("name", "").lower() != (name or "").strip().lower():
                continue
            if not plugin.get("enabled", True):
                return False, f"Plugin '{plugin.get('name')}' is disabled."
            rows = list(repo_entries or [])
            if rows:
                best = sorted(rows, key=lambda r: float(r.get("score", 0) or 0), reverse=True)[0]
                return True, f"{plugin.get('name')}: top suggestion is {best.get('name', 'unknown')} ({best.get('source', '?')}) — {best.get('summary', '')[:120]}"
            return True, f"{plugin.get('name')} ran, but there are no indexed repositories yet."
        return False, f"No plugin named '{name}'."
