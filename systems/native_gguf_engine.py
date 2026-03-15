from __future__ import annotations
import os
from typing import List, Dict, Optional, Tuple

class NativeGGUFEngine:
    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.model = None
        self.loaded_path = ""
        self.last_error = ""
        self.available = False

    def models_dir(self) -> str:
        path = os.path.join(self.root_dir, "models")
        os.makedirs(path, exist_ok=True)
        return path

    def repos_dir(self) -> str:
        path = os.path.join(self.root_dir, "repos")
        os.makedirs(path, exist_ok=True)
        return path

    def scan_models(self) -> List[Dict[str, str]]:
        rows = []
        for name in sorted(os.listdir(self.models_dir())):
            p = os.path.join(self.models_dir(), name)
            if os.path.isfile(p) and name.lower().endswith(".gguf"):
                rows.append({"name": name, "path": p})
        return rows

    def scan_repositories(self) -> List[Dict[str, str]]:
        rows = []
        for name in sorted(os.listdir(self.repos_dir())):
            p = os.path.join(self.repos_dir(), name)
            if os.path.isdir(p):
                rows.append({"name": name, "path": p})
        return rows

    def load(self, model_path: str, n_ctx: int = 4096, n_threads: int = 0, n_gpu_layers: int = 0) -> Tuple[bool, str]:
        model_path = (model_path or "").strip()
        if not model_path:
            return False, "No GGUF model selected."
        if not os.path.isfile(model_path):
            return False, f"GGUF file not found: {model_path}"
        try:
            from llama_cpp import Llama
        except Exception as exc:
            self.available = False
            self.last_error = f"llama-cpp-python not installed: {exc}"
            return False, self.last_error
        try:
            kwargs = {"model_path": model_path, "n_ctx": int(n_ctx or 4096), "verbose": False}
            if int(n_threads or 0) > 0:
                kwargs["n_threads"] = int(n_threads)
            # llama_cpp accepts n_gpu_layers on many builds
            kwargs["n_gpu_layers"] = int(n_gpu_layers or 0)
            self.model = Llama(**kwargs)
            self.loaded_path = model_path
            self.available = True
            self.last_error = ""
            return True, f"Loaded native GGUF model: {os.path.basename(model_path)}"
        except Exception as exc:
            self.model = None
            self.available = False
            self.last_error = str(exc)
            return False, f"Native GGUF load failed: {exc}"

    def unload(self):
        self.model = None
        self.available = False
        self.loaded_path = ""

    def chat(self, system_text: str, user_text: str, temperature: float = 0.7, max_tokens: int = 220) -> Tuple[bool, str]:
        if self.model is None:
            return False, "Native GGUF model is not loaded."
        try:
            prompt = f"<|system|>\n{system_text}\n<|user|>\n{user_text}\n<|assistant|>\n"
            out = self.model(
                prompt,
                max_tokens=int(max_tokens or 220),
                temperature=float(temperature or 0.7),
                stop=["<|end|>", "<|user|>", "<|system|>"],
            )
            text = (((out or {}).get("choices") or [{}])[0].get("text") or "").strip()
            return True, text
        except Exception as exc:
            self.last_error = str(exc)
            return False, f"Native GGUF chat failed: {exc}"
