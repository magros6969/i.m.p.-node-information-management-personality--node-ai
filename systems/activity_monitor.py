from __future__ import annotations
import os
import time
import ctypes


class ActivityMonitor:
    def __init__(self):
        self.enabled = False
        self.last_title = ""
        self.last_process = ""
        self.last_emit = 0.0
        self.last_changed_emit = 0.0
        self.poll_interval = 3.0
        self.change_cooldown = 12.0

    def toggle(self, enabled: bool):
        self.enabled = bool(enabled)

    def snapshot(self) -> dict:
        title = ""
        process = ""
        browser = False
        category = "idle"

        if self.enabled and os.name == "nt":
            try:
                user32 = ctypes.windll.user32
                hwnd = user32.GetForegroundWindow()
                if hwnd:
                    length = user32.GetWindowTextLengthW(hwnd)
                    buff = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buff, length + 1)
                    title = buff.value or ""
            except Exception:
                title = ""

        t = title.lower()
        if any(x in t for x in ("chrome", "firefox", "edge", "brave", "opera", "youtube", "github", "stackoverflow", "reddit", "wikipedia")):
            browser = True
            category = "browser"
        elif any(x in t for x in ("visual studio code", "pycharm", "cursor", "notepad++", ".py", ".js", "github desktop", "visual studio")):
            category = "coding"
        elif any(x in t for x in ("discord", "slack", "telegram", "messages")):
            category = "social"
        elif title:
            category = "desktop"

        return {
            "title": title,
            "process": process,
            "browser": browser,
            "category": category,
            "changed": (title != self.last_title),
        }

    def poll_event(self) -> dict | None:
        now = time.time()
        if not self.enabled or (now - self.last_emit) < self.poll_interval:
            return None
        self.last_emit = now
        snap = self.snapshot()
        title = (snap.get("title") or "").strip()
        if not title:
            return None
        if not snap.get("changed"):
            return None
        if title == self.last_title and (now - self.last_changed_emit) < self.change_cooldown:
            return None
        self.last_title = title
        self.last_process = snap.get("process", "")
        self.last_changed_emit = now
        return snap
