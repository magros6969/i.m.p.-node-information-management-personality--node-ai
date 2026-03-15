
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
from typing import Any

STOPWORDS = {
    "the","and","for","with","that","this","from","your","have","into","while","about","would","could",
    "there","their","they","what","when","where","which","them","just","like","make","ours","start",
    "using","really","been","were","will","then","than","also","over","under","into","onto","each",
    "more","most","very","some","such","much","many","only","able","because","through","being","these",
    "those","here","than","them","ourselves","yourself","himself","herself","itself","again","ever"
}


class SemanticMemoryEngine:
    """Lightweight local semantic memory with deterministic hashed embeddings.

    This is intentionally dependency-light: no external vector DB or ML package
    is required. The embeddings are sparse hashed TF vectors, which is enough
    for semantic-style lookup across repository metadata and remembered facts.
    """

    def __init__(self, root_dir: str = ".", dims: int = 128):
        self.root_dir = root_dir
        self.index_path = os.path.join(root_dir, "semantic_memory_index.json")
        self.dims = max(64, int(dims))
        self.state: dict[str, Any] = {
            "documents": [],
            "last_refresh": 0.0,
            "last_status": "Semantic memory idle.",
            "refresh_runs": 0,
            "source_counts": {},
        }
        self._load()

    # ---------- persistence ----------
    def _load(self):
        if not os.path.isfile(self.index_path):
            return
        try:
            with open(self.index_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self.state.update(data)
            docs = []
            for row in list(self.state.get("documents", []) or []):
                if isinstance(row, dict) and row.get("id") and row.get("text"):
                    docs.append(row)
            self.state["documents"] = docs[-800:]
        except Exception:
            self.state["documents"] = []

    def _save(self):
        payload = dict(self.state)
        payload["documents"] = list(self.state.get("documents", []))[-800:]
        with open(self.index_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

    def state_payload(self) -> dict[str, Any]:
        payload = dict(self.state)
        payload["document_count"] = len(self.state.get("documents", []))
        return payload

    def load_state(self, data: dict[str, Any] | None):
        if not isinstance(data, dict):
            return
        merged = dict(self.state)
        merged.update(data)
        merged["documents"] = list(merged.get("documents", []))[-800:]
        self.state = merged

    # ---------- embedding ----------
    def _tokens(self, text: str) -> list[str]:
        parts = re.findall(r"[A-Za-z0-9_./:+-]+", (text or "").lower())
        tokens: list[str] = []
        for chunk in parts:
            clean = chunk.strip("._-/:+")
            if len(clean) < 3 or clean in STOPWORDS:
                continue
            tokens.append(clean)
        return tokens[:256]

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dims
        tokens = self._tokens(text)
        if not tokens:
            return vec
        for token in tokens:
            h = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16)
            idx = h % self.dims
            sign = -1.0 if ((h >> 8) & 1) else 1.0
            vec[idx] += sign
        mag = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / mag for v in vec]

    def _similarity(self, a: list[float], b: list[float]) -> float:
        if not a or not b:
            return 0.0
        return float(sum(x * y for x, y in zip(a, b)))

    def _find_doc(self, doc_id: str) -> dict[str, Any] | None:
        for row in self.state.get("documents", []):
            if row.get("id") == doc_id:
                return row
        return None

    # ---------- ingestion ----------
    def upsert_document(self, doc_id: str, text: str, *, kind: str = "note", source: str = "local", name: str = "", meta: dict[str, Any] | None = None):
        doc_id = (doc_id or "").strip()
        text = (text or "").strip()
        if not doc_id or not text:
            return
        row = {
            "id": doc_id,
            "kind": kind,
            "source": source,
            "name": name or doc_id,
            "text": text[:4000],
            "meta": dict(meta or {}),
            "timestamp": time.time(),
            "embedding": self._embed(text[:4000]),
        }
        docs = [d for d in self.state.get("documents", []) if d.get("id") != doc_id]
        docs.append(row)
        self.state["documents"] = docs[-800:]

    def ingest_repository_entries(self, rows: list[dict[str, Any]] | None, limit: int = 24) -> tuple[int, str]:
        count = 0
        for row in list(rows or [])[: max(1, int(limit))]:
            if not isinstance(row, dict):
                continue
            name = row.get("name", "unknown")
            source = row.get("source", "repository")
            summary = row.get("summary", "") or row.get("notes", "") or row.get("category", "")
            tags = row.get("tags", [])
            score = row.get("score", 0)
            url = row.get("url", "")
            text = f"{name}. {summary}. Tags: {', '.join(tags[:12])}. Source: {source}. Score: {score}. URL: {url}"
            self.upsert_document(
                f"repo::{source}::{name}".lower(),
                text,
                kind="repository",
                source=source,
                name=name,
                meta={"url": url, "tags": list(tags[:20]), "score": score, "category": row.get("category", "")},
            )
            count += 1
        self.state["source_counts"]["repositories"] = len([d for d in self.state.get("documents", []) if d.get("kind") == "repository"])
        self.state["last_refresh"] = time.time()
        self.state["refresh_runs"] = int(self.state.get("refresh_runs", 0)) + 1
        self.state["last_status"] = f"Indexed {count} repository document(s) into semantic memory."
        self._save()
        return count, self.state["last_status"]

    def ingest_memory_state(self, memory_payload: dict[str, Any] | None, limit: int = 24) -> tuple[int, str]:
        memory_payload = dict(memory_payload or {})
        count = 0
        for row in list(memory_payload.get("facts", []) or [])[-limit:]:
            if isinstance(row, dict):
                text = row.get("text", "")
            else:
                text = str(row)
            if not text:
                continue
            key = hashlib.md5(text.encode("utf-8")).hexdigest()[:16]
            self.upsert_document(f"fact::{key}", text, kind="fact", source="memory", name=text[:48], meta={})
            count += 1
        for row in list(memory_payload.get("episodes", []) or [])[-min(limit, 12):]:
            if not isinstance(row, dict):
                continue
            text = f"User said: {row.get('user', '')}. IMP replied: {row.get('reply', '')}. Core: {row.get('core', '')}"
            key = hashlib.md5(text.encode("utf-8")).hexdigest()[:16]
            self.upsert_document(f"episode::{key}", text, kind="episode", source="memory", name=row.get("core", "episode"), meta={})
            count += 1
        self.state["source_counts"]["memory"] = len([d for d in self.state.get("documents", []) if d.get("source") == "memory"])
        self.state["last_refresh"] = time.time()
        self.state["refresh_runs"] = int(self.state.get("refresh_runs", 0)) + 1
        self.state["last_status"] = f"Indexed {count} memory document(s) into semantic memory."
        self._save()
        return count, self.state["last_status"]

    def refresh_from_sources(self, repo_entries: list[dict[str, Any]] | None = None, memory_payload: dict[str, Any] | None = None) -> str:
        a, _ = self.ingest_repository_entries(repo_entries or [], limit=36)
        b, _ = self.ingest_memory_state(memory_payload or {}, limit=24)
        self.state["last_status"] = f"Semantic memory refreshed. Repository docs: {a}. Memory docs: {b}."
        self._save()
        return self.state["last_status"]

    # ---------- retrieval ----------
    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        query = (query or "").strip()
        if not query:
            return []
        qvec = self._embed(query)
        results = []
        for row in self.state.get("documents", []):
            score = self._similarity(qvec, row.get("embedding", []))
            if score <= 0:
                continue
            enriched = dict(row)
            enriched["similarity"] = round(score, 4)
            results.append(enriched)
        results.sort(key=lambda r: (-float(r.get("similarity", 0.0)), r.get("name", "")))
        return results[: max(1, min(int(top_k), 12))]

    def explain(self, query: str) -> str:
        query = (query or "").strip()
        if not query:
            return "Provide a concept or repository name to explain."
        normalized = query.lower()
        for row in self.state.get("documents", []):
            if normalized == str(row.get("name", "")).lower():
                text = row.get("text", "")
                return f"{row.get('name', 'Unknown')}: {text[:320]}"
        results = self.search(query, top_k=1)
        if not results:
            return f"No semantic memory hits for '{query}'."
        row = results[0]
        return f"{row.get('name', 'Unknown')} [{row.get('kind', 'doc')}, {row.get('source', 'local')}]: {row.get('text', '')[:320]}"

    def related(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        query = (query or "").strip()
        if not query:
            return []
        anchor = None
        normalized = query.lower()
        for row in self.state.get("documents", []):
            if normalized == str(row.get("name", "")).lower() or normalized in str(row.get("id", "")).lower():
                anchor = row
                break
        if anchor is None:
            matches = self.search(query, top_k=1)
            anchor = matches[0] if matches else None
        if anchor is None:
            return []
        avec = anchor.get("embedding", [])
        related = []
        for row in self.state.get("documents", []):
            if row.get("id") == anchor.get("id"):
                continue
            score = self._similarity(avec, row.get("embedding", []))
            if score <= 0:
                continue
            enriched = dict(row)
            enriched["similarity"] = round(score, 4)
            related.append(enriched)
        related.sort(key=lambda r: (-float(r.get("similarity", 0.0)), r.get("name", "")))
        return related[: max(1, min(int(top_k), 12))]

    def stats(self) -> dict[str, Any]:
        docs = list(self.state.get("documents", []))
        kinds: dict[str, int] = {}
        for row in docs:
            kind = row.get("kind", "doc")
            kinds[kind] = int(kinds.get(kind, 0)) + 1
        return {
            "document_count": len(docs),
            "kind_counts": kinds,
            "last_status": self.state.get("last_status", ""),
            "refresh_runs": int(self.state.get("refresh_runs", 0)),
        }

    def status_text(self) -> str:
        stats = self.stats()
        return (
            f"Semantic memory online. Documents: {stats.get('document_count', 0)}. "
            f"Refresh runs: {stats.get('refresh_runs', 0)}. Last status: {stats.get('last_status', '')}"
        )
