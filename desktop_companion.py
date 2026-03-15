from __future__ import annotations

import math
import tkinter as tk
import customtkinter as ctk

from hive_crt_avatar import CRTAvatar


PALETTE_MAP = {
    "calm": {"shell": "#0d1a1d", "border": "#70f0ff", "text": "#d4fbff", "glow": "#56d6ea"},
    "curious": {"shell": "#141224", "border": "#9b7cff", "text": "#eee9ff", "glow": "#8b73ff"},
    "focused": {"shell": "#1d170e", "border": "#ffbb44", "text": "#fff2cc", "glow": "#f4c542"},
    "warm": {"shell": "#0f1a19", "border": "#39d4a2", "text": "#d7fff5", "glow": "#34c78e"},
    "alert": {"shell": "#24170f", "border": "#ff8c42", "text": "#fff1e6", "glow": "#ff944d"},
    "haunted": {"shell": "#141221", "border": "#6e7cff", "text": "#e3e8ff", "glow": "#7682ff"},
    "corrupted": {"shell": "#240d10", "border": "#ff4f6a", "text": "#ffe3e7", "glow": "#ff4960"},
}
EMOTION_MAP = {
    "calm": "neutral",
    "curious": "neutral",
    "focused": "neutral",
    "warm": "happy",
    "alert": "angry",
    "haunted": "sad",
    "corrupted": "angry",
}


class DesktopCompanionWindow:
    def __init__(self, master, on_feed=None, on_configure=None, on_credits=None, on_quit=None):
        self.master = master
        self.on_feed = on_feed
        self.on_configure = on_configure
        self.on_credits = on_credits
        self.on_quit = on_quit
        self._drag_start = None
        self._bubble_hide_after = None
        self._last_speech = ""
        self.overlay_mode = True
        self.menu_open = False
        self.radial_buttons = []

        self.win = tk.Toplevel(master)
        self.win.title("I.M.P-Node Companion")
        self.win.geometry("235x300+40+120")
        self.win.minsize(200, 240)
        self.win.configure(bg="#050607")
        self.overlay_mode = True
        try:
            self.win.wm_attributes("-alpha", 0.98)
        except Exception:
            pass

        self.shell = ctk.CTkFrame(self.win, fg_color="#0d1a1d", corner_radius=18, border_width=2, border_color="#70f0ff")
        self.shell.pack(fill="both", expand=True, padx=8, pady=8)

        self.header = ctk.CTkFrame(self.shell, fg_color="transparent")
        self.header.pack(fill="x", padx=10, pady=(8, 4))
        self.header.grid_columnconfigure(1, weight=1)

        self.menu_btn = None

        self.title_label = ctk.CTkLabel(self.header, text="I.M.P-Node", anchor="w", font=ctk.CTkFont(size=16, weight="bold"))
        self.title_label.grid(row=0, column=0, sticky="ew")

        self.mood_label = ctk.CTkLabel(self.header, text="calm", anchor="e")
        self.mood_label.grid(row=0, column=1, sticky="e", padx=(8, 0))

        self.bubble = ctk.CTkTextbox(self.shell, height=54, fg_color="#0a0b0d")
        self.bubble.pack(fill="x", padx=10, pady=(0, 6))
        self.bubble.insert("end", "Companion shell online.")
        self.bubble.configure(state="disabled")

        self.canvas_shell = ctk.CTkFrame(self.shell, fg_color="#050607", corner_radius=16, border_width=1, border_color="#2b4045")
        self.canvas_shell.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        self.canvas = tk.Canvas(self.canvas_shell, bg="black", highlightthickness=0, bd=0, relief="flat")
        self.canvas.place(relx=0.5, rely=0.5, anchor="center", relwidth=1.0, relheight=1.0)
        self.avatar = CRTAvatar(self.canvas)

        self.controls = ctk.CTkFrame(self.shell, fg_color="transparent")
        self.controls.pack_forget()
        self.feed_btn = None
        self.assets_btn = None
        self.overview_btn = None
        self.overlay_btn = None

        self.footer = ctk.CTkFrame(self.shell, fg_color="transparent")
        self.footer.pack(fill="x", padx=10, pady=(0, 8))
        self.footer.grid_columnconfigure((0, 1), weight=1)
        self.quick_feed = ctk.CTkLabel(self.footer, text="neo-crt shell", anchor="w")
        self.quick_feed.grid(row=0, column=0, sticky="w")
        self.quick_hint = ctk.CTkLabel(self.footer, text="overlay on", anchor="e")
        self.quick_hint.grid(row=0, column=1, sticky="e")
        self._set_overlay_mode(True)

        self.menu = None

        for widget in (self.win, self.shell, self.header, self.canvas_shell, self.canvas, self.title_label, self.mood_label, self.quick_feed, self.quick_hint):
            widget.bind("<ButtonPress-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._drag)
            

        self.win.bind("<Configure>", self._on_resize)
        self.win.after(80, self._on_resize)
        self.win.after(1500, self._keep_above)

    def _set_overlay_mode(self, enabled: bool):
        self.overlay_mode = bool(enabled)
        try:
            self.win.attributes("-topmost", self.overlay_mode)
        except Exception:
            pass
        try:
            self.win.lift()
        except Exception:
            pass
        if hasattr(self, "quick_hint"):
            self.quick_hint.configure(text="overlay on" if self.overlay_mode else "overlay off")

    def toggle_overlay_mode(self):
        self._set_overlay_mode(not self.overlay_mode)

    def _keep_above(self):
        try:
            if not self.win.winfo_exists():
                return
            if self.overlay_mode:
                try:
                    self.win.attributes("-topmost", True)
                    self.win.lift()
                except Exception:
                    pass
            self.win.after(1500, self._keep_above)
        except Exception:
            return

    def _show_menu(self, event=None):
        return

    def _start_drag(self, event):
        self._drag_start = (event.x_root, event.y_root, self.win.winfo_x(), self.win.winfo_y())

    def _drag(self, event):
        if not self._drag_start:
            return
        sx, sy, wx, wy = self._drag_start
        dx = event.x_root - sx
        dy = event.y_root - sy
        self.win.geometry(f"+{wx + dx}+{wy + dy}")

    def _on_resize(self, _event=None):
        try:
            if not self.win.winfo_exists():
                return
            if not self.canvas_shell.winfo_exists():
                return
            if not self.canvas.winfo_exists():
                return
            w = max(240, self.canvas_shell.winfo_width())
            h = max(220, self.canvas_shell.winfo_height())
            side = max(150, min(w - 18, h - 18, 238))
            self.canvas.configure(width=side, height=side)
            if self.menu_open:
                self._position_radial_buttons()
        except Exception:
            return

    def _clear_radial(self):
        for btn in self.radial_buttons:
            try:
                btn.destroy()
            except Exception:
                pass
        self.radial_buttons = []
        self.menu_open = False

    def _position_radial_buttons(self):
        if not self.radial_buttons:
            return
        self.canvas_shell.update_idletasks()
        shell_w = max(220, self.canvas_shell.winfo_width())
        shell_h = max(220, self.canvas_shell.winfo_height())
        cx, cy = shell_w / 2, shell_h / 2
        radius = max(78, min(shell_w, shell_h) * 0.34)
        total = len(self.radial_buttons)
        for idx, btn in enumerate(self.radial_buttons):
            angle = (-math.pi / 2) + (2 * math.pi * idx / total)
            x = cx + math.cos(angle) * radius
            y = cy + math.sin(angle) * radius
            btn.place(x=x, y=y, anchor="center")

    def toggle_radial_menu(self):
        self._show_compact_menu()

    def show_bubble(self, text: str, timeout_ms: int = 5200):
        if not text:
            return
        if self._bubble_hide_after:
            try:
                self.win.after_cancel(self._bubble_hide_after)
            except Exception:
                pass
            self._bubble_hide_after = None
        self.bubble.configure(state="normal")
        self.bubble.delete("1.0", "end")
        self.bubble.insert("end", text)
        self.bubble.configure(state="disabled")
        self._last_speech = text
        self._bubble_hide_after = self.win.after(timeout_ms, self._restore_bubble)

    def _restore_bubble(self):
        self.bubble.configure(state="normal")
        self.bubble.delete("1.0", "end")
        self.bubble.insert("end", self._last_speech or "Companion shell online.")
        self.bubble.configure(state="disabled")
        self._bubble_hide_after = None


    def update_from_snapshot(self, snap, legacy_snapshot: dict, reply_text: str, ui_cards: list[str] | None = None):
        mood = ((getattr(snap, "personality_state", {}) or {}).get("mood_label", "calm") or "calm").lower()
        palette = PALETTE_MAP.get(mood, PALETTE_MAP["calm"])
        emotion = EMOTION_MAP.get(mood, "neutral")
        core_id = getattr(snap, "core_id", "Scientist")
        pet = getattr(snap, "pet", {}) or {}

        try:
            self.shell.configure(fg_color=palette["shell"], border_color=palette["border"])
            self.canvas_shell.configure(border_color=palette["glow"])
            self.title_label.configure(text_color=palette["text"], text=core_id)
            self.mood_label.configure(text=f"{mood}", text_color=palette["border"])
            self.quick_feed.configure(text_color=palette["text"])
            self.quick_hint.configure(text_color=palette["border"])
        except Exception:
            pass

        try:
            self.avatar.set_core(core_id)
            self.avatar.set_dialogue_emotion(emotion, intensity=float(getattr(snap, "intensity", 0.5)))
            self.avatar.update(legacy_snapshot)
        except Exception:
            pass

        cards = ui_cards or []
        pet_name = pet.get("active_pet", pet.get("name", "no familiar"))
        if cards:
            self.quick_feed.configure(text=f"{pet_name} // {cards[0][:28]}")
        else:
            self.quick_feed.configure(text=f"{core_id} // {pet_name} // {mood}")
    def speak(self, text: str):
        if not text:
            return
        try:
            self.avatar.speak(text)
        except Exception:
            pass
        self.show_bubble(text)

    def close(self):
        self._clear_radial()
        try:
            self.win.destroy()
        except Exception:
            pass
