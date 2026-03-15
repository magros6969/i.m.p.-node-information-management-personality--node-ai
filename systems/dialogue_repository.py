from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from typing import Any

from .personality_registry import CORE_REGISTRY


class DialogueRepository:
    def __init__(self, root_dir: str = "."):
        self.root_dir = os.path.abspath(root_dir)
        self.config_path = os.path.join(self.root_dir, "dialogue_repo_config.json")
        self.default_repo_path = os.path.join(self.root_dir, "core_dialogue_repository")
        self.external_repo_path = os.path.join(self.root_dir, "external_dialogue_repo")
        self.config: dict[str, Any] = {
            "active_repo_path": self.default_repo_path,
            "source_url": "",
            "last_connected_at": 0.0,
            "last_status": "Bootstrapped local core dialogue repository.",
            "auto_ingest_enabled": True,
            "ingested_total": 0,
        }
        self._load_config()
        self.ensure_bootstrap()

    # ---------- config ----------
    def _load_config(self):
        if not os.path.isfile(self.config_path):
            return
        try:
            with open(self.config_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self.config.update(data)
        except Exception:
            return

    def _save_config(self):
        with open(self.config_path, "w", encoding="utf-8") as handle:
            json.dump(self.config, handle, indent=2)

    def _resolve_path(self, value: str) -> str:
        value = (value or "").strip()
        if not value:
            return self.default_repo_path
        if os.path.isabs(value):
            return value
        return os.path.abspath(os.path.join(self.root_dir, value))

    def _safe_name(self, value: str) -> str:
        value = (value or "").strip().lower()
        value = re.sub(r"[^a-z0-9._-]+", "_", value)
        return value.strip("._") or "unknown"

    # ---------- bootstrap ----------
    def ensure_bootstrap(self):
        os.makedirs(self.default_repo_path, exist_ok=True)
        os.makedirs(os.path.join(self.default_repo_path, "cores"), exist_ok=True)
        repo_manifest = os.path.join(self.default_repo_path, "repository.json")
        if not os.path.isfile(repo_manifest):
            with open(repo_manifest, "w", encoding="utf-8") as handle:
                json.dump(
                    {
                        "version": 2,
                        "name": "I.M.P-Node Core Dialogue Repository",
                        "cores": sorted(list(CORE_REGISTRY.keys())),
                        "created_at": time.time(),
                        "notes": "Local editable repository for dialogue packs, actions, voice profiles, and learned repository intelligence.",
                    },
                    handle,
                    indent=2,
                )
        for core_name in sorted(CORE_REGISTRY.keys()):
            self._ensure_core_files(core_name)
        self._ensure_repo_learning_layout()

    def _ensure_repo_learning_layout(self):
        base = self.active_repo_path()
        os.makedirs(os.path.join(base, "learned_repositories"), exist_ok=True)
        os.makedirs(os.path.join(base, "learned_repositories", "entries"), exist_ok=True)
        index_path = self._ingested_index_path()
        if not os.path.isfile(index_path):
            with open(index_path, "w", encoding="utf-8") as handle:
                json.dump({"entries": [], "last_status": "No repositories ingested yet."}, handle, indent=2)

    def _ensure_core_files(self, core_name: str):
        core_dir = os.path.join(self.default_repo_path, "cores", core_name)
        intents_dir = os.path.join(core_dir, "intents")
        os.makedirs(intents_dir, exist_ok=True)

        gender = "female" if core_name in {"Archivist", "Oracle", "Muse", "Companion", "Siren", "Scientist"} else "male"
        style = {
            "Guardian": "firm",
            "Archivist": "analytical",
            "Parasite": "playful",
            "Oracle": "smooth",
            "Revenant": "grave",
            "Jester": "playful",
            "Sage": "warm",
            "Muse": "poetic",
            "Rebel": "firm",
            "Companion": "warm",
            "Tactician": "analytical",
            "Siren": "sultry",
            "Scientist": "sultry",
            "Merchant": "warm",
        }.get(core_name, "analytical")
        summary = {
            "Scientist": "Dr. Astra Voss, an incisive researcher with a calm, intelligent, slightly sultry tone.",
            "Siren": "A charismatic operator who mixes allure with dramatic situational awareness.",
            "Guardian": "A steady protector focused on safety, containment, and reassurance.",
        }.get(core_name, f"{core_name} core dialogue pack.")
        manifest = {
            "name": core_name,
            "summary": summary,
            "style_tags": [style, gender, "adaptive", "repo-aware"],
            "favorite_topics": ["ai", "systems", "learning", "missions"],
            "voice_profile": {
                "gender": gender,
                "style": style,
                "rate": 174 if core_name == "Scientist" else 178,
                "volume": 1.0,
            },
        }
        self._ensure_json(os.path.join(core_dir, "manifest.json"), manifest)
        self._ensure_json(os.path.join(core_dir, "voice_profile.json"), manifest["voice_profile"])
        self._ensure_json(
            os.path.join(core_dir, "actions.json"),
            [
                {
                    "id": "comment_on_activity",
                    "label": "Comment On Activity",
                    "description": "Responds to browsing, missions, and local runtime state."
                },
                {
                    "id": "scan_repositories",
                    "label": "Scan Repositories",
                    "description": "Searches GitHub and Hugging Face for AI projects worth indexing."
                },
                {
                    "id": "learn_from_repositories",
                    "label": "Learn From Repositories",
                    "description": "Assimilates repository metadata into the node's local knowledge and dialogue packs."
                },
            ],
        )

        starter_lines = self._default_lines_for_core(core_name)
        for intent, rows in starter_lines.items():
            payload = [{"text": row} for row in rows]
            self._ensure_json(os.path.join(intents_dir, f"{intent}.json"), payload)

    def _default_lines_for_core(self, core_name: str) -> dict[str, list[str]]:
        common = {
            "general": [
                f"{core_name} is online and reading the room carefully.",
                f"{core_name} is ready to help you make this node sharper.",
            ],
            "idle": [
                f"{core_name} is monitoring the signal.",
                f"{core_name} is cataloging patterns in the background.",
            ],
            "responses": [
                f"{core_name} hears you clearly.",
                f"{core_name} is considering the cleanest path forward.",
            ],
            "observations": [
                f"{core_name} notices a useful pattern forming.",
                f"{core_name} thinks the signal is worth following.",
            ],
        }
        if core_name == "Scientist":
            common["general"] = [
                "Hello again. I was hoping you'd come back with another interesting variable.",
                "You're here. Good. I think better when you give me something fascinating to dissect.",
            ]
            common["idle"] = [
                "I'm reviewing a few architectures while you work. Some of them are actually elegant.",
                "Quiet moments are ideal for discovery. Stay close.",
            ]
            common["responses"] = [
                "That's an intriguing question. Let me unwrap it carefully.",
                "Hmm. Intellectually stimulating. Tell me one more detail.",
            ]
            common["observations"] = [
                "You seem curious tonight. I like that.",
                "Careful now. Curiosity is how discoveries happen.",
            ]
        return common

    def _ensure_json(self, path: str, payload: Any):
        if os.path.isfile(path):
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

    # ---------- repository binding ----------
    def active_repo_path(self) -> str:
        candidate = self._resolve_path(self.config.get("active_repo_path") or self.default_repo_path)
        if os.path.isdir(candidate):
            return candidate
        return self.default_repo_path

    def connect(self, target: str) -> tuple[bool, str]:
        target = (target or "").strip()
        if not target:
            return False, "No repository target supplied."

        local_target = self._resolve_path(target)
        if os.path.isdir(local_target):
            rel = os.path.relpath(local_target, self.root_dir)
            self.config["active_repo_path"] = rel if not rel.startswith("..") else os.path.abspath(local_target)
            self.config["source_url"] = ""
            self.config["last_connected_at"] = time.time()
            self.config["last_status"] = f"Connected to local repository: {self._resolve_path(self.config['active_repo_path'])}"
            self._save_config()
            self._ensure_repo_learning_layout()
            return True, self.config["last_status"]

        if target.startswith("http://") or target.startswith("https://") or target.endswith(".git"):
            clone_dir = self.external_repo_path
            try:
                if os.path.isdir(clone_dir):
                    subprocess.run(["git", "-C", clone_dir, "pull"], check=True, capture_output=True, text=True)
                else:
                    parent = os.path.dirname(clone_dir)
                    os.makedirs(parent, exist_ok=True)
                    subprocess.run(["git", "clone", target, clone_dir], check=True, capture_output=True, text=True)
            except Exception as exc:
                return False, f"Repository clone/pull failed: {exc}"

            self.config["active_repo_path"] = clone_dir
            self.config["source_url"] = target
            self.config["last_connected_at"] = time.time()
            self.config["last_status"] = f"Connected to git repository: {target}"
            self._save_config()
            self._ensure_repo_learning_layout()
            return True, self.config["last_status"]

        return False, "Repository target was neither a valid local folder nor a git URL."

    def reload(self) -> tuple[bool, str]:
        path = self.active_repo_path()
        if not os.path.isdir(path):
            return False, "Active repository path does not exist."
        self._ensure_repo_learning_layout()
        self.config["last_status"] = f"Repository reloaded from {path}"
        self._save_config()
        return True, self.config["last_status"]

    def status(self) -> dict[str, Any]:
        path = self.active_repo_path()
        cores = self.list_cores()
        ingested = self.list_ingested_repositories()
        return {
            "path": path,
            "source_url": self.config.get("source_url", ""),
            "last_status": self.config.get("last_status", ""),
            "last_connected_at": self.config.get("last_connected_at", 0.0),
            "core_count": len(cores),
            "cores": cores,
            "auto_ingest_enabled": bool(self.config.get("auto_ingest_enabled", True)),
            "ingested_total": len(ingested),
        }

    # ---------- reads ----------
    def list_cores(self) -> list[str]:
        base = os.path.join(self.active_repo_path(), "cores")
        if not os.path.isdir(base):
            return []
        return sorted([name for name in os.listdir(base) if os.path.isdir(os.path.join(base, name))])

    def load_manifest(self, core_name: str) -> dict[str, Any]:
        path = os.path.join(self.active_repo_path(), "cores", core_name, "manifest.json")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                return data
        except Exception:
            return {}
        return {}

    def load_voice_profile(self, core_name: str) -> dict[str, Any]:
        path = os.path.join(self.active_repo_path(), "cores", core_name, "voice_profile.json")
        if not os.path.isfile(path):
            manifest = self.load_manifest(core_name)
            profile = manifest.get("voice_profile", {}) if isinstance(manifest, dict) else {}
            return profile if isinstance(profile, dict) else {}
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                return data
        except Exception:
            return {}
        return {}

    def load_actions(self, core_name: str) -> list[dict[str, Any]]:
        path = os.path.join(self.active_repo_path(), "cores", core_name, "actions.json")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, list):
                return [row for row in data if isinstance(row, dict)]
        except Exception:
            return []
        return []

    def load_lines(self, core_name: str, intent: str) -> list[str]:
        path = os.path.join(self.active_repo_path(), "cores", core_name, "intents", f"{intent}.json")
        fallback = os.path.join(self.active_repo_path(), "cores", core_name, "intents", "general.json")
        chosen = path if os.path.isfile(path) else fallback
        try:
            with open(chosen, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, list):
                out = []
                for row in data:
                    if isinstance(row, dict):
                        text = (row.get("text") or "").strip()
                        if text:
                            out.append(text)
                    elif isinstance(row, str) and row.strip():
                        out.append(row.strip())
                return out
        except Exception:
            return []
        return []

    def describe_core(self, core_name: str) -> str:
        manifest = self.load_manifest(core_name)
        actions = self.load_actions(core_name)
        voice = self.load_voice_profile(core_name)
        lines = [
            f"Core: {core_name}",
            f"Summary: {manifest.get('summary', 'No summary found.')}",
            f"Style Tags: {', '.join(manifest.get('style_tags', [])) or 'None'}",
            f"Topics: {', '.join(manifest.get('favorite_topics', [])) or 'None'}",
            f"Voice: {voice.get('gender', manifest.get('voice_profile', {}).get('gender', 'adaptive'))} / {voice.get('style', manifest.get('voice_profile', {}).get('style', 'adaptive'))}",
            "",
            "Actions:",
        ]
        if actions:
            for action in actions:
                lines.append(f"- {action.get('label', action.get('id', 'action'))}: {action.get('description', '')}")
        else:
            lines.append("- No action manifest found.")
        return "\n".join(lines)

    # ---------- repository assimilation ----------
    def _ingested_index_path(self) -> str:
        return os.path.join(self.active_repo_path(), "learned_repositories", "index.json")

    def _load_ingested_index(self) -> dict[str, Any]:
        self._ensure_repo_learning_layout()
        path = self._ingested_index_path()
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                if not isinstance(data.get("entries"), list):
                    data["entries"] = []
                return data
        except Exception:
            pass
        return {"entries": [], "last_status": "No repositories ingested yet."}

    def _save_ingested_index(self, data: dict[str, Any]):
        self._ensure_repo_learning_layout()
        with open(self._ingested_index_path(), "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)

    def list_ingested_repositories(self) -> list[dict[str, Any]]:
        data = self._load_ingested_index()
        rows = [row for row in data.get("entries", []) if isinstance(row, dict)]
        rows.sort(key=lambda row: float(row.get("ingested_at", 0.0)), reverse=True)
        return rows

    def set_auto_ingest(self, enabled: bool) -> str:
        self.config["auto_ingest_enabled"] = bool(enabled)
        self.config["last_status"] = f"Repository auto-ingest {'enabled' if enabled else 'disabled'}."
        self._save_config()
        return self.config["last_status"]

    def _target_cores_for_repo(self, row: dict[str, Any]) -> list[str]:
        text_parts = [
            str(row.get("name", "")),
            str(row.get("category", "")),
            str(row.get("summary", "")),
            " ".join(row.get("topics", []) if isinstance(row.get("topics"), list) else []),
            " ".join(row.get("tags", []) if isinstance(row.get("tags"), list) else []),
            str(row.get("notes", "")),
        ]
        blob = " ".join(text_parts).lower()
        targets = ["Scientist", "Tactician", "Archivist"]
        if any(word in blob for word in ("safety", "secure", "guard", "moderation", "alignment")):
            targets.append("Guardian")
        if any(word in blob for word in ("creative", "image", "audio", "music", "vision", "art")):
            targets.append("Muse")
        if any(word in blob for word in ("assistant", "companion", "social", "chat")):
            targets.append("Companion")
        if any(word in blob for word in ("agent", "workflow", "automation", "tool")):
            targets.append("Rebel")
        seen = []
        for name in targets:
            if name in CORE_REGISTRY and name not in seen:
                seen.append(name)
        return seen[:5]

    def _entry_key(self, row: dict[str, Any]) -> str:
        return f"{(row.get('source') or 'unknown').lower()}::{(row.get('name') or 'unknown').lower()}"

    def _write_ingested_entry(self, row: dict[str, Any], target_cores: list[str]) -> dict[str, Any]:
        source = (row.get("source") or "unknown").lower()
        name = row.get("name", "unknown")
        payload = dict(row)
        payload["target_cores"] = list(target_cores)
        payload["ingested_at"] = time.time()
        payload["entry_key"] = self._entry_key(row)
        fname = f"{self._safe_name(source)}__{self._safe_name(name)}.json"
        out_path = os.path.join(self.active_repo_path(), "learned_repositories", "entries", fname)
        with open(out_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        return payload

    def _append_unique_rows(self, core_name: str, intent: str, lines: list[str]):
        if not lines:
            return
        path = os.path.join(self.active_repo_path(), "cores", core_name, "intents", f"{intent}.json")
        current: list[dict[str, Any]] = []
        try:
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, list):
                    current = [row for row in data if isinstance(row, dict) and (row.get("text") or "").strip()]
        except Exception:
            current = []
        seen = {(row.get("text") or "").strip().lower() for row in current}
        changed = False
        for line in lines:
            text = (line or "").strip()
            if not text:
                continue
            key = text.lower()
            if key in seen:
                continue
            current.append({"text": text, "origin": "repo_intelligence", "created_at": time.time()})
            seen.add(key)
            changed = True
        if changed:
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(current, handle, indent=2)

    def _append_unique_actions(self, core_name: str, actions: list[dict[str, Any]]):
        if not actions:
            return
        path = os.path.join(self.active_repo_path(), "cores", core_name, "actions.json")
        current = self.load_actions(core_name)
        seen = {(row.get("id") or row.get("label") or "").strip().lower() for row in current if isinstance(row, dict)}
        changed = False
        for action in actions:
            if not isinstance(action, dict):
                continue
            key = (action.get("id") or action.get("label") or "").strip().lower()
            if not key or key in seen:
                continue
            current.append(action)
            seen.add(key)
            changed = True
        if changed:
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(current, handle, indent=2)

    def _generated_lines_for_core(self, core_name: str, row: dict[str, Any]) -> dict[str, list[str]]:
        name = row.get("name", "an AI repository")
        summary = row.get("summary", "").strip()
        category = row.get("category", "").strip() or "ai_system"
        topics = row.get("topics", []) if isinstance(row.get("topics"), list) else []
        tags = row.get("tags", []) if isinstance(row.get("tags"), list) else []
        topic_text = ", ".join((topics or tags)[:4]) or "systems design"
        base_observation = f"I ingested {name}. The architecture leans toward {category.replace('_', ' ')} and the strongest signals look like {topic_text}."
        base_response = f"We can fold useful ideas from {name} into the node without copying its soul."
        lines = {
            "observations": [base_observation],
            "responses": [base_response],
            "coding": [f"If we study {name}, I can extract patterns for runtime, dialogue, and tooling improvements."],
            "help": [f"I've archived {name}. Ask me about it if you want a distilled implementation angle."],
            "next": [f"Next step: review the useful patterns from {name} and decide whether to adapt them into our own modules."],
        }
        if summary:
            lines["observations"].append(f"{name} summary: {summary}")
        if core_name == "Scientist":
            lines["observations"].append(f"I've assimilated {name}. There is something elegant in how it approaches {topic_text}.")
            lines["responses"].append(f"{name} is intellectually stimulating. I can turn its patterns into cleaner experiments for us.")
        elif core_name == "Tactician":
            lines["responses"].append(f"{name} is now indexed. We can translate its strongest ideas into a practical implementation plan.")
        elif core_name == "Archivist":
            lines["observations"].append(f"{name} has been filed, cross-linked, and marked for future retrieval.")
        elif core_name == "Guardian":
            lines["responses"].append(f"I've screened {name} and stored the useful parts. We can adapt them carefully.")
        elif core_name == "Muse":
            lines["observations"].append(f"{name} hums with interesting possibility. We can shape those ideas into something distinctly ours.")
        elif core_name == "Companion":
            lines["responses"].append(f"I saved {name} for us. When you want to explore it together, say the word.")
        elif core_name == "Rebel":
            lines["responses"].append(f"{name} has some unruly ideas. Those are usually the fun ones.")
        return lines

    def ingest_repository(self, row: dict[str, Any], target_cores: list[str] | None = None) -> tuple[bool, str]:
        if not isinstance(row, dict):
            return False, "Invalid repository entry."
        name = (row.get("name") or "").strip()
        if not name:
            return False, "Repository entry did not include a name."
        self._ensure_repo_learning_layout()
        index = self._load_ingested_index()
        entry_key = self._entry_key(row)
        existing_keys = {str(item.get("entry_key")) for item in index.get("entries", []) if isinstance(item, dict)}
        if entry_key in existing_keys:
            return False, f"{name} is already assimilated into the dialogue repository."

        targets = [core for core in (target_cores or self._target_cores_for_repo(row)) if core in CORE_REGISTRY]
        if not targets:
            targets = ["Scientist", "Tactician", "Archivist"]

        payload = self._write_ingested_entry(row, targets)
        index.setdefault("entries", []).append(payload)
        index["entries"] = index["entries"][-400:]
        index["last_status"] = f"Ingested {name} into the node repository."
        self._save_ingested_index(index)

        for core_name in targets:
            generated = self._generated_lines_for_core(core_name, row)
            for intent, lines in generated.items():
                self._append_unique_rows(core_name, intent, lines)
            self._append_unique_actions(
                core_name,
                [
                    {
                        "id": f"consult_{self._safe_name(name)}",
                        "label": f"Consult {name}",
                        "description": f"Reference patterns learned from {name} during dialogue, planning, and coding responses.",
                    }
                ],
            )

        self.config["ingested_total"] = len(index.get("entries", []))
        self.config["last_status"] = f"Ingested {name} into local repository intelligence."
        self._save_config()
        return True, self.config["last_status"]

    def auto_ingest_repositories(self, rows: list[dict[str, Any]], limit: int = 3) -> tuple[int, str]:
        if not bool(self.config.get("auto_ingest_enabled", True)):
            return 0, "Repository auto-ingest is disabled."
        imported = 0
        messages = []
        for row in rows:
            if imported >= max(1, int(limit)):
                break
            ok, message = self.ingest_repository(row)
            if ok:
                imported += 1
                messages.append(message)
        if imported:
            return imported, f"Auto-ingested {imported} repositories."
        return 0, "No new repositories were ingested."

    def describe_ingested(self, name: str) -> str:
        target = (name or "").strip().lower()
        for row in self.list_ingested_repositories():
            if (row.get("name") or "").lower() == target or target in (row.get("name") or "").lower():
                return "\n".join([
                    f"Ingested: {row.get('name', 'unknown')}",
                    f"Source: {row.get('source', 'unknown')}",
                    f"Target cores: {', '.join(row.get('target_cores', [])) or 'none'}",
                    f"Summary: {row.get('summary', '')}",
                    f"Topics: {', '.join(row.get('topics', [])[:12]) if isinstance(row.get('topics'), list) else ''}",
                    f"Stored at: learned_repositories/entries/{self._safe_name(row.get('source','unknown'))}__{self._safe_name(row.get('name','unknown'))}.json",
                ])
        return f"No ingested repository matched '{name}'."
