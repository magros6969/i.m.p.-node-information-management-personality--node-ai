from __future__ import annotations

import time
from typing import Any


class AutonomousLearningEngine:
    def __init__(self):
        self.state: dict[str, Any] = {
            "enabled": False,
            "interval_seconds": 1800,
            "watch_queries": [
                {"source": "github", "query": "local llm python"},
                {"source": "huggingface", "query": "gguf reasoning"},
            ],
            "last_run": 0.0,
            "last_status": "Autonomous learning idle.",
            "runs": 0,
            "auto_ingest_enabled": True,
            "ingested_total": 0,
        }

    def tick(
        self,
        repo_intelligence,
        dialogue_evolution=None,
        active_core: str = "",
        dialogue_repository=None,
        cognitive_memory=None,
    ) -> tuple[bool, str]:
        if not self.state.get("enabled", False):
            return False, "Autonomous learning is disabled."
        now = time.time()
        interval = max(60, int(self.state.get("interval_seconds", 1800)))
        if now - float(self.state.get("last_run", 0.0)) < interval:
            return False, "Autonomous learning interval not reached."
        messages = []
        before = {f"{(row.get('source') or '').lower()}::{(row.get('name') or '').lower()}" for row in repo_intelligence.list_entries()}
        for row in list(self.state.get("watch_queries", []) or [])[:4]:
            source = row.get("source", "github")
            query = row.get("query", "")
            ok, message = repo_intelligence.scan(source, query, limit=5)
            messages.append(message if ok else f"{source}:{query} failed")
        after_rows = repo_intelligence.list_entries()
        new_rows = [row for row in after_rows if f"{(row.get('source') or '').lower()}::{(row.get('name') or '').lower()}" not in before]

        ingested = 0
        if self.state.get("auto_ingest_enabled", True) and dialogue_repository is not None:
            ingested, ingest_message = dialogue_repository.auto_ingest_repositories(new_rows or after_rows, limit=4)
            if ingest_message:
                messages.append(ingest_message)
            self.state["ingested_total"] = int(self.state.get("ingested_total", 0)) + int(ingested)
            if cognitive_memory is not None and ingested:
                top = (new_rows or after_rows)[:ingested]
                for entry in top:
                    name = entry.get("name", "unknown repository")
                    summary = entry.get("summary", "") or entry.get("category", "")
                    cognitive_memory.remember_fact(f"Assimilated repository {name}. {summary}".strip())

        if dialogue_evolution is not None and active_core:
            rows = (new_rows or after_rows)[:3]
            if rows:
                dialogue_evolution.evolve_core(active_core, rows)
                messages.append(f"Evolved {active_core} from {len(rows)} indexed repositories.")

        self.state["last_run"] = now
        self.state["runs"] = int(self.state.get("runs", 0)) + 1
        self.state["last_status"] = " | ".join(messages[:4]) if messages else "Autonomous learning ran."
        return True, self.state["last_status"]

    def configure(self, enabled: bool | None = None, interval_seconds: int | None = None):
        if enabled is not None:
            self.state["enabled"] = bool(enabled)
        if interval_seconds is not None:
            self.state["interval_seconds"] = max(60, int(interval_seconds))

    def set_auto_ingest(self, enabled: bool) -> str:
        self.state["auto_ingest_enabled"] = bool(enabled)
        self.state["last_status"] = f"Autonomous repository assimilation {'enabled' if enabled else 'disabled'}."
        return self.state["last_status"]

    def add_watch(self, source: str, query: str) -> str:
        source = (source or "").strip().lower() or "github"
        query = (query or "").strip()
        if not query:
            return "Provide a non-empty watch query."
        rows = list(self.state.get("watch_queries", []) or [])
        rows.append({"source": source, "query": query})
        self.state["watch_queries"] = rows[-12:]
        self.state["last_status"] = f"Added watch query {source}:{query}."
        return self.state["last_status"]

    def status_text(self) -> str:
        return (
            f"Autonomous learning {'enabled' if self.state.get('enabled') else 'disabled'}. "
            f"Assimilation {'on' if self.state.get('auto_ingest_enabled', True) else 'off'}. "
            f"Runs: {int(self.state.get('runs', 0))}. "
            f"Ingested: {int(self.state.get('ingested_total', 0))}. "
            f"Watch queries: {len(self.state.get('watch_queries', []))}. "
            f"Last status: {self.state.get('last_status', '')}"
        )


    def next_run_seconds(self) -> int:
        now = time.time()
        interval = max(60, int(self.state.get("interval_seconds", 1800)))
        if not self.state.get("enabled", False):
            return interval
        last_run = float(self.state.get("last_run", 0.0) or 0.0)
        if last_run <= 0:
            return 0
        remaining = int(interval - max(0.0, now - last_run))
        return max(0, remaining)

    def status_payload(self) -> dict[str, Any]:
        payload = dict(self.state)
        payload["next_run_seconds"] = self.next_run_seconds()
        return payload

    def state_payload(self) -> dict[str, Any]:
        return dict(self.status_payload())

    def load_state(self, data: dict[str, Any] | None):
        if not isinstance(data, dict):
            return
        self.state.update(data)
