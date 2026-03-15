from __future__ import annotations

import json
import os
import time
from copy import deepcopy


class CodexEngine:
    def __init__(self, root_dir: str = "."):
        self.root_dir = root_dir
        self.path = os.path.join(root_dir, "codex_state.json")
        self.records = []
        self.encounter_archive = []
        self.load()

    def _trim(self):
        self.records = list(self.records)[-240:]
        self.encounter_archive = list(self.encounter_archive)[-120:]

    def state(self) -> dict:
        return {
            "records": deepcopy(self.records),
            "encounter_archive": deepcopy(self.encounter_archive),
        }

    def load_state(self, payload: dict | None):
        payload = payload or {}
        self.records = list(payload.get("records", []))
        self.encounter_archive = list(payload.get("encounter_archive", []))
        self._trim()

    def load(self):
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                payload = json.load(f) or {}
            self.load_state(payload if isinstance(payload, dict) else {})
        except Exception:
            self.records = []
            self.encounter_archive = []

    def save(self):
        try:
            payload = self.state()
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            os.replace(tmp, self.path)
        except Exception:
            pass

    def _dedupe(self, collection: list, *, key: str, value):
        return [row for row in collection if row.get(key) != value]

    def record_entry(
        self,
        *,
        category: str,
        title: str,
        body: str = "",
        source: str = "system",
        timestamp: float | None = None,
        entry_id: str | None = None,
        metadata: dict | None = None,
    ) -> dict:
        stamp = float(timestamp or time.time())
        row = {
            "category": category or "Codex",
            "title": title or "Untitled Record",
            "body": body or "",
            "source": source,
            "timestamp": stamp,
            "entry_id": entry_id or f"{source}:{int(stamp * 1000)}:{(title or 'entry').lower().replace(' ', '_')[:24]}",
            "metadata": deepcopy(metadata or {}),
            "unlocked": True,
        }
        self.records = self._dedupe(self.records, key="entry_id", value=row["entry_id"])
        self.records.append(row)
        self._trim()
        return row

    def record_encounter(self, encounter: dict | None, *, phase: str = "resolved") -> dict | None:
        encounter = dict(encounter or {})
        if not encounter:
            return None
        stamp = float(encounter.get("at") or encounter.get("timestamp") or time.time())
        encounter_id = encounter.get("archive_id") or encounter.get("event_uid") or encounter.get("id") or f"encounter:{int(stamp * 1000)}"
        title = encounter.get("title", "Unknown Encounter")
        summary = encounter.get("reward_text") or encounter.get("text") or encounter.get("body") or "An unstable signal crossed the shell."
        detail_lines = [
            f"Phase: {phase.title()}",
            f"Kind: {encounter.get('kind', 'unknown')}",
        ]
        if encounter.get("resolution"):
            detail_lines.append(f"Resolution: {encounter.get('resolution')}")
        if encounter.get("credits_delta"):
            detail_lines.append(f"Credits: {encounter.get('credits_delta'):+d}")
        if encounter.get("data_points_delta"):
            detail_lines.append(f"Data Points: {encounter.get('data_points_delta'):+d}")
        if encounter.get("bonus"):
            detail_lines.extend(["Bonuses:"] + [f"- {line}" for line in list(encounter.get("bonus", []))[:6]])
        detail_lines.extend(["", summary])
        row = {
            "archive_id": f"{encounter_id}:{phase}",
            "encounter_id": encounter_id,
            "category": "Encounter Archive",
            "title": f"{title} // {phase.title()}",
            "body": "\n".join(detail_lines),
            "timestamp": stamp,
            "kind": encounter.get("kind", "unknown"),
            "phase": phase,
            "resolution": encounter.get("resolution"),
            "source": "encounter",
            "unlocked": True,
            "metadata": {
                "server_code": encounter.get("server_code"),
                "zone": encounter.get("zone"),
                "kind": encounter.get("kind"),
            },
        }
        self.encounter_archive = self._dedupe(self.encounter_archive, key="archive_id", value=row["archive_id"])
        self.encounter_archive.append(row)
        self.record_entry(
            category="Encounter Archive",
            title=row["title"],
            body=row["body"],
            source="encounter",
            timestamp=stamp,
            entry_id=row["archive_id"],
            metadata=row.get("metadata", {}),
        )
        self._trim()
        return row

    def record_corruption_event(self, event: dict | None, *, phase: str = "triggered") -> dict | None:
        event = dict(event or {})
        if not event:
            return None
        event_uid = event.get("event_uid") or event.get("id") or f"corruption:{int(time.time()*1000)}"
        title = event.get("title", "Corruption Event")
        body = event.get("body", "")
        severity = str(event.get("severity", "minor")).title()
        extra = []
        effect = dict(event.get("effect", {}) or {})
        if effect.get("credits"):
            extra.append(f"Credits effect: {int(effect.get('credits', 0)):+d}")
        if effect.get("xp"):
            extra.append(f"XP effect: {int(effect.get('xp', 0)):+d}")
        if effect.get("corruption"):
            extra.append(f"Corruption spike: {int(effect.get('corruption', 0)):+d}")
        archive_body = "\n".join([f"Phase: {phase.title()}", f"Severity: {severity}", *extra, "", body]).strip()
        return self.record_entry(
            category="Corruption Archive",
            title=f"{severity} // {title} // {phase.title()}",
            body=archive_body,
            source="corruption",
            timestamp=float(event.get("started_at", 0.0) or time.time()),
            entry_id=f"{event_uid}:{phase}",
            metadata={"severity": severity, "phase": phase},
        )

    def encounter_archive_cards(self) -> list[dict]:
        return list(self.encounter_archive)[-40:]

    def recent_records(self) -> list[dict]:
        return sorted(self.records, key=lambda row: float(row.get("timestamp", 0.0)), reverse=True)

    def category_cards(
        self,
        *,
        lore_entries: list | None = None,
        achievements: list | None = None,
        perk_entries: list | None = None,
        corruption_entries: list | None = None,
        encounter_archive: list | None = None,
        trait_count: int = 0,
    ) -> list[dict]:
        groups = {
            "Lore": len(list(lore_entries or [])),
            "Achievements": len([a for a in list(achievements or []) if a.get("unlocked")]),
            "Perk Archive": len(list(perk_entries or [])),
            "Corruption Archive": len(list(corruption_entries or [])),
            "Encounter Archive": len(list(encounter_archive or [])),
            "Traits": int(trait_count or 0),
            "Recovered Records": len(list(self.records or [])),
        }
        cards = []
        now = time.time()
        for category, count in groups.items():
            body = f"{count} record{'s' if count != 1 else ''} currently indexed."
            cards.append(
                {
                    "category": "Codex Category",
                    "title": category,
                    "body": body,
                    "count": count,
                    "timestamp": now,
                    "unlocked": True,
                    "source": "codex",
                }
            )
        return sorted(cards, key=lambda row: (-int(row.get("count", 0)), row.get("title", "")))
