import tkinter as tk
import math
import time


class HiveMap(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, bg="black", highlightthickness=0)
        self.snapshot = None

    def update(self, snapshot):
        self.snapshot = snapshot
        self._render()

    def _project(self, x, y, z, cx, cy, depth=480):
        scale = depth / max(100, depth + z)
        return cx + x * scale, cy + y * scale, scale

    def _render(self):
        if not self.snapshot:
            return
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 80 or h < 80:
            return
        cx, cy = w // 2, h // 2

        bias = self.snapshot.get("global_bias", {}) if isinstance(self.snapshot, dict) else {}
        logic = float(bias.get("Logic", 0.5))
        empathy = float(bias.get("Empathy", 0.5))
        volatility = float(bias.get("Volatility", 0.5))
        charge = float(self.snapshot.get("charge", 0.5)) if isinstance(self.snapshot, dict) else 0.5
        tension = float(self.snapshot.get("tension", 0.3)) if isinstance(self.snapshot, dict) else 0.3
        social = self.snapshot.get("social", {}) if isinstance(self.snapshot, dict) else {}
        friends = social.get("friends", []) if isinstance(social, dict) else []
        now = time.time()

        # grid floor
        for i in range(-5, 6):
            x1, y1, _ = self._project(i * 70, 140, -260, cx, cy)
            x2, y2, _ = self._project(i * 70, 140, 220, cx, cy)
            self.create_line(x1, y1, x2, y2, fill="#101722")
        for j in range(-3, 5):
            x1, y1, _ = self._project(-350, 140, j * 60, cx, cy)
            x2, y2, _ = self._project(350, 140, j * 60, cx, cy)
            self.create_line(x1, y1, x2, y2, fill="#101722")

        pulse = 28 + 10 * math.sin(now * 2)
        halo_r = 90 + pulse + (charge * 35)
        self.create_oval(cx - halo_r, cy - halo_r, cx + halo_r, cy + halo_r, outline="#1d2d55", width=2)

        # main node
        mx, my, scale = self._project(0, 0, 0, cx, cy)
        core_r = 38 + charge * 18
        self.create_oval(mx - core_r, my - core_r, mx + core_r, my + core_r, fill="#00ffaa", outline="")
        self.create_text(mx, my + core_r + 16, text="IMP Core", fill="#d6f7ff")

        # bias nodes pseudo-3d
        nodes = [
            ("Logic", -220, -20, -70, logic, "#48a8ff"),
            ("Empathy", 220, -10, -30, empathy, "#ff77cc"),
            ("Volatility", 0, -180, 110, volatility, "#ff5b5b"),
        ]
        for name, x, y, z, val, color in nodes:
            px, py, scl = self._project(x, y, z, cx, cy)
            r = 18 + val * 26 * scl
            self.create_line(mx, my, px, py, fill="#344258", width=2)
            self.create_oval(px-r, py-r, px+r, py+r, fill=color, outline="")
            self.create_text(px, py + r + 12, text=f"{name} {val:.2f}", fill="white")

        # friend-linked nodes
        for idx, friend in enumerate(friends[:8]):
            angle = now * 0.3 + idx * 0.85
            orbit = 250 + idx * 18
            x = math.cos(angle) * orbit
            z = math.sin(angle) * orbit
            y = -40 + (idx % 3) * 26
            px, py, scl = self._project(x, y, z, cx, cy)
            r = 14 * scl + 5
            self.create_line(mx, my, px, py, fill="#304a6b", dash=(2, 3))
            self.create_oval(px-r, py-r, px+r, py+r, fill="#ffd166", outline="")
            self.create_text(px, py + r + 10, text=friend.get("name", "Friend"), fill="#ffe9a8")

        if tension > 0.6:
            spike_length = 60 + (tension * 80)
            for angle in range(0, 360, 30):
                rad = math.radians(angle)
                x1 = cx + math.cos(rad) * core_r
                y1 = cy + math.sin(rad) * core_r
                x2 = cx + math.cos(rad) * (core_r + spike_length)
                y2 = cy + math.sin(rad) * (core_r + spike_length)
                self.create_line(x1, y1, x2, y2, fill="#aa0000", width=2)
