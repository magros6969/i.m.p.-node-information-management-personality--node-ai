
from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request
from typing import Any


class AIRepositoryIntelligence:
    """Searches GitHub and Hugging Face for relevant AI repositories/models.

    The scanner is intentionally metadata-first: it collects names, URLs, summaries,
    tags, stars/downloads, and a lightweight notes field. This keeps the feature
    useful without pulling in heavy dependency chains or cloning arbitrary repos.
    """

    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.index_path = os.path.join(root_dir, "ai_repository_index.json")
        self.state: dict[str, Any] = {
            "entries": [],
            "last_scan": 0.0,
            "last_query": "",
            "last_source": "",
            "last_status": "No scans yet.",
        }
        self._load()

    def _load(self):
        if not os.path.isfile(self.index_path):
            return
        try:
            with open(self.index_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self.state.update(data)
            if not isinstance(self.state.get("entries"), list):
                self.state["entries"] = []
        except Exception:
            self.state["entries"] = []

    def _save(self):
        with open(self.index_path, "w", encoding="utf-8") as handle:
            json.dump(self.state, handle, indent=2)

    def _request_json(self, url: str, headers: dict[str, str] | None = None) -> Any:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "IMP-Node/Phase38",
                "Accept": "application/json",
                **(headers or {}),
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)

    def _merge_entries(self, rows: list[dict[str, Any]], source: str, query: str):
        existing = {(e.get("source"), e.get("name")): e for e in self.state.get("entries", []) if isinstance(e, dict)}
        for row in rows:
            key = (row.get("source"), row.get("name"))
            if key in existing:
                existing[key].update(row)
            else:
                existing[key] = row
        self.state["entries"] = sorted(existing.values(), key=lambda e: (e.get("source", ""), -(int(e.get("score", 0)) if str(e.get("score", "")).isdigit() else 0), e.get("name", "")))
        self.state["last_scan"] = time.time()
        self.state["last_query"] = query
        self.state["last_source"] = source
        self.state["last_status"] = f"Indexed {len(rows)} result(s) from {source} for query '{query}'."
        self._save()

    def scan_github(self, query: str, limit: int = 8) -> tuple[bool, list[dict[str, Any]] | str]:
        query = (query or "").strip()
        if not query:
            return False, "No GitHub search query supplied."
        encoded = urllib.parse.quote(query)
        url = f"https://api.github.com/search/repositories?q={encoded}&sort=stars&order=desc&per_page={max(1, min(int(limit), 20))}"
        try:
            data = self._request_json(url, headers={"X-GitHub-Api-Version": "2022-11-28"})
            items = data.get("items", []) if isinstance(data, dict) else []
            rows = []
            for item in items:
                if not isinstance(item, dict):
                    continue
                rows.append({
                    "source": "github",
                    "name": item.get("full_name") or item.get("name") or "",
                    "url": item.get("html_url") or "",
                    "summary": item.get("description") or "No description provided.",
                    "category": "repository",
                    "score": int(item.get("stargazers_count") or 0),
                    "language": item.get("language") or "",
                    "topics": item.get("topics") or [],
                    "updated_at": item.get("updated_at") or "",
                    "notes": f"Stars: {int(item.get('stargazers_count') or 0)} | Forks: {int(item.get('forks_count') or 0)}",
                })
            self._merge_entries(rows, "github", query)
            return True, rows
        except Exception as exc:
            return False, f"GitHub scan failed: {exc}"

    def scan_huggingface(self, query: str, limit: int = 8) -> tuple[bool, list[dict[str, Any]] | str]:
        query = (query or "").strip()
        if not query:
            return False, "No Hugging Face search query supplied."
        encoded = urllib.parse.quote(query)
        url = f"https://huggingface.co/api/models?search={encoded}&limit={max(1, min(int(limit), 20))}&full=true"
        try:
            data = self._request_json(url)
            rows = []
            for item in data if isinstance(data, list) else []:
                if not isinstance(item, dict):
                    continue
                model_id = item.get("id") or item.get("modelId") or ""
                card = item.get("cardData") or {}
                summary = ""
                if isinstance(card, dict):
                    summary = card.get("summary") or card.get("description") or ""
                rows.append({
                    "source": "huggingface",
                    "name": model_id,
                    "url": f"https://huggingface.co/{model_id}" if model_id else "",
                    "summary": summary or "Model repository on the Hugging Face Hub.",
                    "category": item.get("pipeline_tag") or "model",
                    "score": int(item.get("downloads") or 0),
                    "language": "",
                    "topics": item.get("tags") or [],
                    "updated_at": item.get("lastModified") or "",
                    "notes": f"Downloads: {int(item.get('downloads') or 0)} | Likes: {int(item.get('likes') or 0)}",
                })
            self._merge_entries(rows, "huggingface", query)
            return True, rows
        except Exception as exc:
            return False, f"Hugging Face scan failed: {exc}"

    def scan(self, source: str, query: str, limit: int = 8) -> tuple[bool, str]:
        source = (source or "").strip().lower()
        if source in {"gh", "github"}:
            ok, payload = self.scan_github(query, limit=limit)
            if not ok:
                return False, str(payload)
            rows = payload if isinstance(payload, list) else []
            return True, self._format_scan_reply("GitHub", query, rows)
        if source in {"hf", "huggingface", "hub"}:
            ok, payload = self.scan_huggingface(query, limit=limit)
            if not ok:
                return False, str(payload)
            rows = payload if isinstance(payload, list) else []
            return True, self._format_scan_reply("Hugging Face", query, rows)
        if source in {"all", "both"}:
            parts = []
            ok1, msg1 = self.scan("github", query, limit=max(3, limit // 2))
            ok2, msg2 = self.scan("huggingface", query, limit=max(3, limit // 2))
            if ok1:
                parts.append(msg1)
            if ok2:
                parts.append(msg2)
            if parts:
                return True, "\n\n".join(parts)
            return False, f"{msg1} | {msg2}"
        return False, "Scan sources: github | huggingface | all"

    def _format_scan_reply(self, label: str, query: str, rows: list[dict[str, Any]]) -> str:
        if not rows:
            return f"{label} scan found no results for '{query}'."
        lines = [f"{label} scan for '{query}' indexed {len(rows)} result(s):"]
        for row in rows[:8]:
            lines.append(f"- {row.get('name', 'unknown')} — {row.get('summary', '')[:96]}")
        return "\n".join(lines)

    def list_entries(self, source: str = "") -> list[dict[str, Any]]:
        rows = [row for row in self.state.get("entries", []) if isinstance(row, dict)]
        source = (source or "").strip().lower()
        if source:
            rows = [row for row in rows if (row.get("source") or "").lower() == source]
        return rows

    def show_entry(self, name: str) -> dict[str, Any] | None:
        target = (name or "").strip().lower()
        if not target:
            return None
        for row in self.list_entries():
            if (row.get("name") or "").lower() == target:
                return row
        for row in self.list_entries():
            if target in (row.get("name") or "").lower():
                return row
        return None

    def learn_entry(self, name: str) -> tuple[bool, str]:
        row = self.show_entry(name)
        if not row:
            return False, f"No indexed repository matched '{name}'. Run /scan first."
        source = (row.get("source") or "").lower()
        if source == "github":
            full_name = row.get("name", "")
            if "/" in full_name:
                owner, repo = full_name.split("/", 1)
                api_url = f"https://api.github.com/repos/{owner}/{repo}"
                try:
                    data = self._request_json(api_url, headers={"X-GitHub-Api-Version": "2022-11-28"})
                    if isinstance(data, dict):
                        row["summary"] = data.get("description") or row.get("summary", "")
                        row["topics"] = data.get("topics") or row.get("topics", [])
                        row["notes"] = f"Stars: {int(data.get('stargazers_count') or 0)} | Open issues: {int(data.get('open_issues_count') or 0)} | Default branch: {data.get('default_branch') or 'main'}"
                        row["updated_at"] = data.get("updated_at") or row.get("updated_at", "")
                        self._save()
                        return True, self.describe_entry(row)
                except Exception as exc:
                    return False, f"GitHub repo learn failed: {exc}"
        if source == "huggingface":
            repo_id = row.get("name", "")
            api_url = f"https://huggingface.co/api/models/{urllib.parse.quote(repo_id, safe='/')}"
            try:
                data = self._request_json(api_url)
                if isinstance(data, dict):
                    card = data.get("cardData") or {}
                    row["summary"] = (card.get("summary") if isinstance(card, dict) else "") or row.get("summary", "")
                    row["topics"] = data.get("tags") or row.get("topics", [])
                    row["notes"] = f"Downloads: {int(data.get('downloads') or 0)} | Likes: {int(data.get('likes') or 0)} | Pipeline: {data.get('pipeline_tag') or 'model'}"
                    row["updated_at"] = data.get("lastModified") or row.get("updated_at", "")
                    self._save()
                    return True, self.describe_entry(row)
            except Exception as exc:
                return False, f"Hugging Face repo learn failed: {exc}"
        return True, self.describe_entry(row)

    def clear(self) -> str:
        self.state["entries"] = []
        self.state["last_status"] = "Repository intelligence index cleared."
        self._save()
        return self.state["last_status"]

    def describe_entry(self, row: dict[str, Any]) -> str:
        return "\n".join([
            f"Name: {row.get('name', 'unknown')}",
            f"Source: {row.get('source', 'unknown')}",
            f"URL: {row.get('url', '')}",
            f"Category: {row.get('category', '')}",
            f"Summary: {row.get('summary', '')}",
            f"Topics: {', '.join(row.get('topics', [])[:12]) if isinstance(row.get('topics'), list) else ''}",
            f"Notes: {row.get('notes', '')}",
            f"Updated: {row.get('updated_at', '')}",
        ])
