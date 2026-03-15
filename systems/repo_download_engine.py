from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse

def _slug_from_url(url: str) -> str:
    parsed = urlparse(url.strip())
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) >= 2:
        return f"{parts[-2]}__{parts[-1]}"
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", url.strip("/")) or "repository"

class RepoDownloadEngine:
    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir

    def ensure_dir(self, path: str):
        os.makedirs(path, exist_ok=True)
        return path

    def default_repo_root(self):
        path = os.path.join(self.root_dir, "repos")
        os.makedirs(path, exist_ok=True)
        return path

    def list_downloaded(self, base_dir: str):
        if not os.path.isdir(base_dir):
            return []
        rows = []
        for name in sorted(os.listdir(base_dir)):
            p = os.path.join(base_dir, name)
            if os.path.isdir(p):
                rows.append({"name": name, "path": p})
        return rows

    def download(self, url: str, base_dir: str):
        url = (url or "").strip()
        if not url:
            return False, "No URL provided.", ""
        base_dir = base_dir or self.default_repo_root()
        self.ensure_dir(base_dir)
        target_name = _slug_from_url(url)
        target_dir = os.path.join(base_dir, target_name)
        if os.path.isdir(target_dir) and os.listdir(target_dir):
            return True, f"Repository already present at {target_dir}", target_dir

        # Try git first
        git = shutil.which("git")
        if git:
            try:
                proc = subprocess.run(
                    [git, "clone", "--depth", "1", url, target_dir],
                    capture_output=True, text=True, timeout=600
                )
                if proc.returncode == 0:
                    return True, f"Cloned repository into {target_dir}", target_dir
            except Exception as exc:
                pass

        # Try huggingface_hub if available and URL is HF
        if "huggingface.co/" in url:
            try:
                from huggingface_hub import snapshot_download
                parsed = urlparse(url)
                parts = [p for p in parsed.path.split("/") if p]
                if len(parts) >= 2:
                    repo_id = f"{parts[0]}/{parts[1]}"
                    snapshot_download(repo_id=repo_id, local_dir=target_dir, local_dir_use_symlinks=False)
                    return True, f"Downloaded Hugging Face repository into {target_dir}", target_dir
            except Exception:
                pass

        return False, "Download failed. Install git or huggingface_hub on this machine and try again.", target_dir
