from __future__ import annotations

import time
from collections import Counter
from typing import Any

STOPWORDS = {
    "the", "and", "with", "that", "this", "have", "from", "your", "about", "would", "could", "there",
    "their", "they", "what", "when", "where", "which", "them", "into", "while", "because", "want",
    "just", "like", "make", "mine", "ours", "start", "using", "really", "been", "were", "will", "then",
}


class CognitiveMemory:
    def __init__(self):
        self.state: dict[str, Any] = {
            "episodes": [],
            "topics": {},
            "preferences": {},
            "facts": [],
            "last_status": "Memory system idle.",
        }

    def remember_exchange(self, user_text: str, reply_text: str, *, core: str = ""):
        ts = time.time()
        episode = {
            "timestamp": ts,
            "core": core or "",
            "user": (user_text or "").strip()[:500],
            "reply": (reply_text or "").strip()[:800],
        }
        self.state.setdefault("episodes", []).append(episode)
        del self.state["episodes"][:-200]
        for token in self._keywords(user_text):
            self.state.setdefault("topics", {})
            self.state["topics"][token] = int(self.state["topics"].get(token, 0)) + 1
        self.state["last_status"] = f"Stored exchange for core {core or 'unknown'}."

    def remember_fact(self, fact: str):
        fact = (fact or "").strip()
        if not fact:
            return
        self.state.setdefault("facts", []).append({"timestamp": time.time(), "text": fact[:240]})
        del self.state["facts"][:-120]
        self.state["last_status"] = "Stored new fact."

    def set_preference(self, key: str, value: str):
        key = (key or "").strip().lower()
        if not key:
            return
        self.state.setdefault("preferences", {})[key] = (value or "").strip()[:120]
        self.state["last_status"] = f"Preference '{key}' updated."

    def _keywords(self, text: str) -> list[str]:
        raw = [t.lower("en-us") if hasattr(str, "lower") else t.lower() for t in []]  # no-op for static typing
        tokens = []
        for chunk in (text or "").replace("/", " ").replace("-", " ").split():
            clean = "".join(ch for ch in chunk.lower() if ch.isalnum())
            if len(clean) >= 4 and clean not in STOPWORDS:
                tokens.append(clean)
        return tokens[:32]

    def topic_summary(self, limit: int = 8) -> list[tuple[str, int]]:
        items = sorted((self.state.get("topics", {}) or {}).items(), key=lambda kv: (-int(kv[1]), kv[0]))
        return items[:limit]

    def answer(self, text: str) -> str:
        lower = (text or "").strip().lower()
        if lower.startswith("/memory status"):
            return self.status_text()
        if lower.startswith("/memory topics"):
            top = self.topic_summary()
            if not top:
                return "No memory topics captured yet."
            return "Top remembered topics: " + ", ".join(f"{k}({v})" for k, v in top)
        if lower.startswith("/memory facts"):
            facts = self.state.get("facts", [])[-8:]
            if not facts:
                return "No stored facts yet."
            return "Recent facts:\n" + "\n".join(f"- {row.get('text','')}" for row in facts)
        if lower.startswith("/memory show "):
            key = lower.split(" ", 2)[2].strip()
            episodes = [e for e in self.state.get("episodes", []) if key and key in (e.get("user","").lower() + " " + e.get("reply","").lower())]
            if not episodes:
                return f"No memory episodes matched '{key}'."
            lines = [f"Memory hits for '{key}':"]
            for row in episodes[-6:]:
                lines.append(f"- user: {row.get('user','')[:90]} | imp: {row.get('reply','')[:120]}")
            return "\n".join(lines)
        return ""

    def status_text(self) -> str:
        return (
            f"Memory online. Episodes: {len(self.state.get('episodes', []))}, "
            f"topics: {len(self.state.get('topics', {}))}, "
            f"facts: {len(self.state.get('facts', []))}, "
            f"preferences: {len(self.state.get('preferences', {}))}."
        )

    def state_payload(self) -> dict[str, Any]:
        return dict(self.state)

    def load_state(self, data: dict[str, Any] | None):
        if not isinstance(data, dict):
            return
        merged = dict(self.state)
        merged.update(data)
        merged["episodes"] = list(merged.get("episodes", []))[-200:]
        merged["facts"] = list(merged.get("facts", []))[-120:]
        merged["topics"] = dict(merged.get("topics", {}) or {})
        merged["preferences"] = dict(merged.get("preferences", {}) or {})
        self.state = merged
