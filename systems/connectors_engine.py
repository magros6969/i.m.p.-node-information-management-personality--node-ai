
import json
import os


class ConnectorsEngine:
    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.path = os.path.join(root_dir, "connector_settings.json")
        self.state = {
            "discord": {"enabled": False, "bot_token": "", "application_id": "", "guild_id": "", "status": "Disconnected", "notes": "Slash-command bot scaffold ready for token."},
            "github": {"enabled": False, "token": "", "org": "", "repo": "", "status": "Disconnected", "notes": "Repository ingest scaffold ready."},
            "openai": {"enabled": False, "api_key": "", "project": "", "status": "Disconnected", "notes": "Assistant / API scaffold ready."},
            "browser": {"enabled": False, "extension_id": "", "status": "Disconnected", "notes": "Chromium extension bridge ready.", "bridge_host": "127.0.0.1", "bridge_port": 48765, "last_url": "", "last_hostname": ""},
            "stream": {"enabled": False, "platform": "twitch", "channel_url": "", "status": "Disconnected", "notes": "Use platform APIs, not raw scraping."},
            "chub": {"enabled": False, "base_url": "https://inference.chub.ai/v1/chat/completions", "api_key": "", "model": "", "status": "Disconnected", "notes": "Chub/OpenAI-compatible chat endpoint scaffold ready."},
            "local_fallback": {"enabled": True, "character": "astra_voss", "status": "Ready", "notes": "Phase64 local fallback character engine merged."},
            "llm": {
                "enabled": False,
                "provider": "koboldcpp",
                "base_url": "http://127.0.0.1:5001",
                "model": "",
                "model_profile": "auto",
                "model_repo": "",
                "temperature": 0.8,
                "show_reasoning": False,
                "api_key": "",
                "status": "Disconnected",
                "notes": "KoboldCpp OpenAI-compatible chat endpoint scaffold ready.",
                "compatibility_notes": "",
                "last_health": "",
                "last_model_list": [],
            },
            "dialogue_repo": {
                "enabled": True,
                "path": os.path.join(root_dir, "core_dialogue_repository"),
                "source_url": "",
                "status": "Local Repository Ready",
                "notes": "Editable local dialogue repository for all cores.",
            },
            "voice": {
                "tts_enabled": False,
                "tts_voice": "",
                "tts_rate": 185,
                "tts_volume": 1.0,
                "stt_mode": "off",
                "stt_model_path": "",
                "status": "Voice controls available.",
                "notes": "TTS uses pyttsx3. STT uses Vosk + sounddevice.",
            },
            "repo_library": {
                "active_root": os.path.join(root_dir, "repos"),
                "roots": [os.path.join(root_dir, "repos")],
                "sources": ["https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive"],
                "downloaded": [],
                "selected_repo": "",
                "status": "Local Library Ready",
                "notes": "Track extra repository folders and imported sources."
            },
            "native_gguf": {
                "enabled": False,
                "models_root": os.path.join(root_dir, "models"),
                "selected_model": "",
                "loaded_model": "",
                "n_ctx": 4096,
                "n_threads": 0,
                "n_gpu_layers": 0,
                "status": "Idle",
                "notes": "Native GGUF loader uses llama-cpp-python directly, without KoboldCpp."
            },
        }
        self.load()

    def load(self):
        if os.path.isfile(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    for k, v in data.items():
                        if k in self.state and isinstance(v, dict):
                            self.state[k].update(v)
            except Exception:
                pass

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, indent=2)

    def set_value(self, connector: str, key: str, value):
        if connector in self.state and key in self.state[connector]:
            self.state[connector][key] = value
            self.save()
            return True
        return False

    def toggle(self, connector: str, enabled: bool):
        if connector in self.state:
            self.state[connector]["enabled"] = bool(enabled)
            self.state[connector]["status"] = "Configured" if enabled else "Disconnected"
            self.save()
            return True
        return False

    def summary(self):
        payload = {}
        for name, data in self.state.items():
            payload[name] = {
                "enabled": bool(data.get("enabled", data.get("tts_enabled", False) or data.get("stt_mode", "off") != "off")),
                "status": data.get("status", "Unknown"),
                "notes": data.get("notes", ""),
            }
        return payload


def add_repo_root(self, path: str):
    path = (path or "").strip()
    if not path:
        return False
    cfg = self.state.setdefault("repo_library", {"active_root": path, "roots": [], "sources": []})
    roots = cfg.setdefault("roots", [])
    if path not in roots:
        roots.append(path)
    if not cfg.get("active_root"):
        cfg["active_root"] = path
    cfg["status"] = "Library Ready"
    self.save()
    return True

def set_active_repo_root(self, path: str):
    path = (path or "").strip()
    if not path:
        return False
    cfg = self.state.setdefault("repo_library", {"active_root": path, "roots": [], "sources": []})
    roots = cfg.setdefault("roots", [])
    if path not in roots:
        roots.append(path)
    cfg["active_root"] = path
    cfg["status"] = "Active Root Set"
    self.save()
    return True

def add_repo_source(self, source: str):
    source = (source or "").strip()
    if not source:
        return False
    cfg = self.state.setdefault("repo_library", {"active_root": "", "roots": [], "sources": []})
    sources = cfg.setdefault("sources", [])
    if source not in sources:
        sources.append(source)
    cfg["status"] = "Source Tracked"
    self.save()
    return True


def add_downloaded_repo(self, path: str):
    path = (path or "").strip()
    if not path:
        return False
    cfg = self.state.setdefault("repo_library", {"active_root": "", "roots": [], "sources": [], "downloaded": [], "selected_repo": ""})
    rows = cfg.setdefault("downloaded", [])
    if path not in rows:
        rows.append(path)
    if not cfg.get("selected_repo"):
        cfg["selected_repo"] = path
    cfg["status"] = "Repository Downloaded"
    self.save()
    return True

def set_selected_repo(self, path: str):
    path = (path or "").strip()
    if not path:
        return False
    cfg = self.state.setdefault("repo_library", {"active_root": "", "roots": [], "sources": [], "downloaded": [], "selected_repo": ""})
    rows = cfg.setdefault("downloaded", [])
    if path not in rows:
        rows.append(path)
    cfg["selected_repo"] = path
    cfg["status"] = "Selected Repository Ready"
    self.save()
    return True
