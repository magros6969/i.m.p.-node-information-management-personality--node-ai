from __future__ import annotations

import json
import os
import random
import time
from typing import Any


class DialogueEvolution:
    def __init__(self, repository, root_dir: str = "."):
        self.repository = repository
        self.root_dir = os.path.abspath(root_dir)
        self.state_path = os.path.join(self.root_dir, "dialogue_evolution_state.json")
        self.state: dict[str, Any] = {
            "last_status": "Dialogue evolution idle.",
            "history": [],
        }
        self._load()

    def _load(self):
        if not os.path.isfile(self.state_path):
            return
        try:
            with open(self.state_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self.state.update(data)
        except Exception:
            pass

    def _save(self):
        with open(self.state_path, "w", encoding="utf-8") as handle:
            json.dump(self.state, handle, indent=2)

    def _core_intents_dir(self, core_name: str) -> str:
        return os.path.join(self.repository.active_repo_path(), "cores", core_name, "intents")

    def evolve_core(self, core_name: str, repo_rows: list[dict[str, Any]] | None = None) -> tuple[bool, str]:
        core_name = (core_name or "").strip()
        if not core_name:
            return False, "Provide a core name."
        if core_name not in self.repository.list_cores():
            return False, f"Core '{core_name}' not found."
        rows = list(repo_rows or [])[:3]
        intents_dir = self._core_intents_dir(core_name)
        os.makedirs(intents_dir, exist_ok=True)
        manifest = self.repository.load_manifest(core_name)
        style = ((manifest or {}).get("voice_profile", {}) or {}).get("style", "analytical")
        generated = {
            "idle": [],
            "observations": [],
            "responses": [],
        }
        if rows:
            for row in rows:
                tag_text = ", ".join((row.get("tags") or [])[:4])
                name = row.get("name", "unknown project")
                generated["observations"].append(
                    f"I'm indexing {name}. The architecture hints at {tag_text or 'useful research angles'}."
                )
                generated["responses"].append(
                    f"{name} looks promising. We could borrow structural ideas without cloning its identity outright."
                )
                if style in {"sultry", "smooth"}:
                    generated["idle"].append(
                        f"I've been studying {name}. Clever work is always attractive."
                    )
                else:
                    generated["idle"].append(
                        f"I've been studying {name}. There may be practical ideas worth extracting."
                    )
        else:
            generated["idle"].append("I'm refining my phrasing matrices while the network stays quiet.")
            generated["responses"].append("I can keep sharpening this core if you want more distinct phrasing.")
        written = 0
        for intent_name, lines in generated.items():
            if not lines:
                continue
            path = os.path.join(intents_dir, f"{intent_name}.json")
            payload = {"intent": intent_name, "lines": lines, "generated_at": time.time()}
            try:
                if os.path.isfile(path):
                    with open(path, "r", encoding="utf-8") as handle:
                        existing = json.load(handle)
                    prior = list((existing or {}).get("lines", []) or [])
                    payload["lines"] = list(dict.fromkeys(prior + lines))[-80:]
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(payload, handle, indent=2)
                written += 1
            except Exception:
                continue
        note = {
            "timestamp": time.time(),
            "core": core_name,
            "rows": [r.get("name", "") for r in rows],
            "written": written,
        }
        self.state.setdefault("history", []).append(note)
        self.state["history"] = self.state["history"][-60:]
        self.state["last_status"] = f"Evolved {core_name} with {written} intent file(s)."
        self._save()
        return True, self.state["last_status"]

    def status_text(self) -> str:
        return self.state.get("last_status", "Dialogue evolution idle.")

    def state_payload(self) -> dict[str, Any]:
        return dict(self.state)

    def load_state(self, data: dict[str, Any] | None):
        if not isinstance(data, dict):
            return
        self.state.update(data)
