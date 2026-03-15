
from __future__ import annotations

import json
import os
import re
import time
from typing import Any


class KnowledgeGraphEngine:
    """Simple AI knowledge graph built from repository metadata and semantic memory."""

    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.path = os.path.join(root_dir, "ai_knowledge_graph.json")
        self.state: dict[str, Any] = {
            "nodes": {},
            "edges": [],
            "last_build": 0.0,
            "last_status": "Knowledge graph idle.",
        }
        self._load()

    def _load(self):
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self.state.update(data)
        except Exception:
            pass

    def _save(self):
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(self.state, handle, indent=2)

    def _tokens(self, text: str) -> set[str]:
        raw = set()
        for token in re.findall(r"[A-Za-z0-9_./:+-]+", (text or "").lower()):
            token = token.strip("._-/:+")
            if len(token) >= 3:
                raw.add(token)
        return raw

    def rebuild(self, repo_entries: list[dict[str, Any]] | None = None, semantic_docs: list[dict[str, Any]] | None = None) -> str:
        repo_entries = list(repo_entries or [])
        semantic_docs = list(semantic_docs or [])
        nodes: dict[str, dict[str, Any]] = {}
        edges: list[dict[str, Any]] = []

        for row in repo_entries:
            name = row.get("name", "unknown")
            text = f"{row.get('summary', '')} {' '.join(row.get('tags', [])[:12])} {row.get('category', '')}"
            tokens = sorted(self._tokens(text))[:24]
            nodes[name] = {
                "name": name,
                "kind": "repository",
                "source": row.get("source", "unknown"),
                "tokens": tokens,
                "score": row.get("score", 0),
                "url": row.get("url", ""),
            }

        semantic_names = set()
        for row in semantic_docs:
            name = row.get("name", "")
            if not name or name in nodes or name in semantic_names:
                continue
            semantic_names.add(name)
            tokens = sorted(self._tokens(row.get("text", "")))[:20]
            nodes[name] = {
                "name": name,
                "kind": row.get("kind", "semantic"),
                "source": row.get("source", "local"),
                "tokens": tokens,
                "score": row.get("similarity", 0),
                "url": row.get("meta", {}).get("url", "") if isinstance(row.get("meta"), dict) else "",
            }

        names = list(nodes.keys())
        for i, a in enumerate(names):
            atokens = set(nodes[a].get("tokens", []))
            if not atokens:
                continue
            for b in names[i + 1:]:
                btokens = set(nodes[b].get("tokens", []))
                shared = sorted(atokens & btokens)
                if len(shared) < 2:
                    continue
                edges.append({
                    "source": a,
                    "target": b,
                    "weight": len(shared),
                    "shared": shared[:8],
                })

        self.state["nodes"] = nodes
        self.state["edges"] = sorted(edges, key=lambda e: (-int(e.get("weight", 0)), e.get("source", ""), e.get("target", "")))[:500]
        self.state["last_build"] = time.time()
        self.state["last_status"] = f"Built knowledge graph with {len(nodes)} nodes and {len(self.state['edges'])} edges."
        self._save()
        return self.state["last_status"]

    def related(self, name: str, top_k: int = 6) -> list[dict[str, Any]]:
        name = (name or "").strip()
        rows = []
        for edge in self.state.get("edges", []):
            if edge.get("source") == name:
                rows.append({"name": edge.get("target"), "weight": edge.get("weight", 0), "shared": edge.get("shared", [])})
            elif edge.get("target") == name:
                rows.append({"name": edge.get("source"), "weight": edge.get("weight", 0), "shared": edge.get("shared", [])})
        rows.sort(key=lambda r: (-int(r.get("weight", 0)), r.get("name", "")))
        return rows[: max(1, min(int(top_k), 12))]

    def explain(self, name: str) -> str:
        node = self.state.get("nodes", {}).get(name)
        if not node:
            return f"No graph node named '{name}'."
        related = self.related(name, top_k=4)
        rel = ", ".join(r.get("name", "?") for r in related) if related else "none"
        return f"{name} [{node.get('kind', 'node')}, {node.get('source', 'local')}] tokens={', '.join(node.get('tokens', [])[:8]) or 'n/a'} related={rel}"

    def state_payload(self) -> dict[str, Any]:
        return dict(self.state)

    def load_state(self, data: dict[str, Any] | None):
        if not isinstance(data, dict):
            return
        merged = dict(self.state)
        merged.update(data)
        self.state = merged

    def stats(self) -> dict[str, Any]:
        return {
            "node_count": len(self.state.get("nodes", {})),
            "edge_count": len(self.state.get("edges", [])),
            "last_status": self.state.get("last_status", ""),
        }
