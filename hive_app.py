from __future__ import annotations

import math
import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

from hive_crt_avatar import CRTAvatar
from desktop_companion import DesktopCompanionWindow
from systems.tts_engine import TTSEngine
from systems.stt_engine import SpeechToTextEngine


def _safe_pct(value, mult=100):
    try:
        return f"{float(value) * mult:.0f}%"
    except Exception:
        return "0%"


def _safe_float(value, digits=2):
    try:
        return f"{float(value):.{digits}f}"
    except Exception:
        return f"{0:.{digits}f}"


class _NullAvatar:
    def speak(self, *_args, **_kwargs):
        return
    def update(self, *_args, **_kwargs):
        return

class CompanionDock(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)
        self.grid_columnconfigure(0, weight=1)
        title = ctk.CTkLabel(self, text="Companion Mirror", font=ctk.CTkFont(size=16, weight="bold"), anchor="w")
        title.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        self.status = ctk.CTkLabel(self, text="Floating companion active. Internal face mirror hidden.", justify="left", anchor="w")
        self.status.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        self.speech = ctk.CTkTextbox(self, height=70)
        self.speech.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.speech.insert("end", "Companion shell online.")
        self.speech.configure(state="disabled")
        self.avatar = _NullAvatar()

    def _resize_canvas(self):
        return

    def set_speech(self, text: str):
        new_text = text or ""
        if getattr(self, "_speech_cache", None) == new_text:
            return
        self.speech.configure(state="normal")
        self.speech.delete("1.0", "end")
        self.speech.insert("end", new_text)
        self.speech.configure(state="disabled")
        self._speech_cache = new_text

    def set_status(self, text: str):
        self.status.configure(text=text or "")

    def update_avatar(self, legacy_snapshot: dict):
        return


class HiveApp(ctk.CTk):



    PAGES = [
        "Overview",
        "Inventory",
        "Market",
        "Progression",
        "Mutation",
        "NetMap",
        "WorldMap",
        "Cores",
        "Social",
        "Lore",
        "Assets",
        "Intelligence",
        "Settings",
        "Log",
    ]

    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.last_snapshot = None
        self._last_chat_render = ""
        self._connector_fields_seeded = False
        self._list_caches = {}
        self.__dict__["_selection_memory"] = {}
        self._selected_rows = {}
        self._textbox_cache = {}
        self._list_signatures = {}
        self.tts = TTSEngine()
        self.stt = SpeechToTextEngine()
        self.autospeak_var = tk.BooleanVar(value=False)

        self.title("I.M.P-Node // Emotional Desktop Companion")
        self.geometry("1220x730")
        self.minsize(980, 640)

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.grid_columnconfigure(2, weight=7)

        self._build_topbar()
        # sidebar disabled

        self._build_chat_column()
        self._build_right_column()
        self.desktop_companion = DesktopCompanionWindow(
            self,
            on_feed=self._feed_pet,
            on_configure=lambda: self.tools.set("Assets"),
            on_credits=lambda: self.tools.set("Overview"),
            on_quit=self._on_close,
        )
        self._seed_connector_fields()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Configure>", self._on_window_resize)
        self.after(120, self.poll)
        self.after(180, self._apply_responsive_layout)


    def _toggle_tts(self):
        try:
            enabled = bool(self.autospeak_var.get())
        except Exception:
            enabled = False
        try:
            if hasattr(self.tts, "set_enabled"):
                self.tts.set_enabled(enabled)
            elif enabled and hasattr(self.tts, "enable"):
                self.tts.enable()
            elif (not enabled) and hasattr(self.tts, "disable"):
                self.tts.disable()
        except Exception:
            pass
        try:
            if hasattr(self, "tts_status"):
                if hasattr(self.tts, "status_text"):
                    self.tts_status.configure(text=self.tts.status_text())
                else:
                    self.tts_status.configure(text="TTS on" if enabled else "TTS off")
        except Exception:
            pass

    def _speak_last(self):
        text = getattr(self, "_last_chat_render", "") or ""
        if not text and hasattr(self, "_current_reply"):
            try:
                text = self._current_reply() or ""
            except Exception:
                text = ""
        if not text:
            return
        try:
            if hasattr(self, "_prepare_tts_for_current_core"):
                self._prepare_tts_for_current_core()
        except Exception:
            pass
        try:
            if hasattr(self.tts, "set_enabled") and getattr(self.tts, "available", True):
                self.tts.set_enabled(True)
            if hasattr(self.tts, "speak"):
                self.tts.speak(text)
        except Exception:
            pass
        try:
            if hasattr(self, "desktop_companion") and hasattr(self.desktop_companion, "speak"):
                self.desktop_companion.speak(text)
        except Exception:
            pass
        try:
            if hasattr(self, "tts_status"):
                if hasattr(self.tts, "status_text"):
                    self.tts_status.configure(text=self.tts.status_text())
                else:
                    self.tts_status.configure(text="Voice requested")
        except Exception:
            pass

    def _dictate_chat(self):
        try:
            heard = ""
            if hasattr(self.stt, "listen_once"):
                heard = self.stt.listen_once() or ""
            elif hasattr(self.stt, "transcribe_once"):
                heard = self.stt.transcribe_once() or ""
            if heard and hasattr(self, "chat_input"):
                self.chat_input.delete(0, "end")
                self.chat_input.insert(0, heard)
            if hasattr(self, "stt_status"):
                if hasattr(self.stt, "status_text"):
                    self.stt_status.configure(text=self.stt.status_text())
                else:
                    self.stt_status.configure(text="Dictation ready" if heard else "No speech detected")
        except Exception as exc:
            try:
                if hasattr(self, "stt_status"):
                    self.stt_status.configure(text=f"STT unavailable: {exc}")
            except Exception:
                pass

    # ---------- UI construction ----------

    def _on_window_resize(self, _event=None):
        self.after_idle(self._apply_responsive_layout)

    def _apply_responsive_layout(self):
        width = max(1, self.winfo_width())
        height = max(1, self.winfo_height())

        if width < 1120:
            self.grid_columnconfigure(1, weight=2)
            self.grid_columnconfigure(2, weight=7)
        else:
            self.grid_columnconfigure(1, weight=2)
            self.grid_columnconfigure(2, weight=6)

        compact = width < 1220 or height < 740
        try:
            self._layout_chat_actions(compact)
        except Exception:
            pass
        try:
            self.companion._resize_canvas()
        except Exception:
            pass

        # responsive market layout: keep holdings visible on smaller widths
        try:
            if width < 1280:
                self.market_upper.grid_columnconfigure(0, weight=1, minsize=220)
                self.market_upper.grid_columnconfigure(1, weight=1, minsize=220)
                self.market_upper.grid_columnconfigure(2, weight=0, minsize=0)
                self.market_left.grid(row=0, column=0, sticky="nsew", padx=(0, 4), pady=(0, 4))
                self.market_center.grid(row=0, column=1, sticky="nsew", padx=(4, 0), pady=(0, 4))
                self.market_right.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=0, pady=(4, 0))
            else:
                self.market_left.grid(row=0, column=0, sticky="nsew", padx=(0, 4), pady=0)
                self.market_center.grid(row=0, column=1, sticky="nsew", padx=4, pady=0)
                self.market_right.grid(row=0, column=2, columnspan=1, sticky="nsew", padx=(4, 0), pady=0)
        except Exception:
            pass

    def _layout_chat_actions(self, compact: bool):
        widgets = (self.autospeak, self.tts_status, self.speak_last_btn, self.feed_btn, self.mic_btn, self.stt_status)
        for widget in widgets:
            widget.grid_forget()

        if compact:
            self.autospeak.grid(row=0, column=0, sticky="w", padx=6, pady=4)
            self.tts_status.grid(row=0, column=1, sticky="ew", padx=6, pady=4)
            self.speak_last_btn.grid(row=1, column=0, sticky="ew", padx=6, pady=4)
            self.feed_btn.grid(row=1, column=1, sticky="ew", padx=6, pady=4)
            self.mic_btn.grid(row=2, column=0, sticky="ew", padx=6, pady=4)
            self.stt_status.grid(row=2, column=1, sticky="ew", padx=6, pady=4)
            for idx in range(2):
                self.chat_actions.grid_columnconfigure(idx, weight=1)
        else:
            self.autospeak.grid(row=0, column=0, sticky="w", padx=6, pady=6)
            self.tts_status.grid(row=0, column=1, sticky="ew", padx=6, pady=6)
            self.speak_last_btn.grid(row=0, column=2, sticky="ew", padx=6, pady=6)
            self.feed_btn.grid(row=0, column=3, sticky="ew", padx=6, pady=6)
            self.mic_btn.grid(row=1, column=0, sticky="ew", padx=6, pady=6)
            self.stt_status.grid(row=1, column=1, columnspan=3, sticky="ew", padx=6, pady=6)
            for idx in range(4):
                self.chat_actions.grid_columnconfigure(idx, weight=1)

    def _build_topbar(self):
        self.topbar = ctk.CTkFrame(self)
        self.topbar.grid(row=0, column=0, columnspan=3, sticky="ew", padx=10, pady=(10, 8))
        self.topbar.grid_columnconfigure(0, weight=1)
        self.topbar.grid_columnconfigure(1, weight=1)

        self.header_title = ctk.CTkLabel(
            self.topbar,
            text="I.M.P-Node // Unified Shell",
            font=ctk.CTkFont(size=20, weight="bold"),
            anchor="w",
        )
        self.header_title.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 2))

        self.header_status = ctk.CTkLabel(self.topbar, text="Booting…", anchor="e", justify="right")
        self.header_status.grid(row=0, column=1, sticky="ew", padx=12, pady=(8, 2))

        self.header_sub = ctk.CTkLabel(self.topbar, text="Single sidebar navigation • persistent chat • responsive shell", anchor="w")
        self.header_sub.grid(row=1, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 8))

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self)
        self.sidebar.grid(row=1, column=0, sticky="nsw", padx=(10, 8), pady=(0, 10))
        self.sidebar.grid_rowconfigure(8, weight=1)

        brand = ctk.CTkLabel(self.sidebar, text="MENU", font=ctk.CTkFont(size=16, weight="bold"))
        brand.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 8))

        self.menu_compact_hint = ctk.CTkLabel(
            self.sidebar,
            text="Compact navigation active.\nUse radial menu or cycle tools.",
            justify="left",
        )
        self.menu_compact_hint.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.menu_open_btn = ctk.CTkButton(self.sidebar, text="Open Radial Menu", command=self._toggle_radial_nav)
        self.menu_open_btn.grid(row=2, column=0, sticky="ew", padx=12, pady=4)

        cycle_bar = ctk.CTkFrame(self.sidebar)
        cycle_bar.grid(row=3, column=0, sticky="ew", padx=12, pady=4)
        cycle_bar.grid_columnconfigure((0, 1, 2), weight=1)

        self.prev_page_btn = ctk.CTkButton(cycle_bar, text="◀ Prev", command=lambda: self._cycle_page(-1))
        self.prev_page_btn.grid(row=0, column=0, sticky="ew", padx=4, pady=4)

        self.current_page_label = ctk.CTkLabel(cycle_bar, text="Overview", anchor="center")
        self.current_page_label.grid(row=0, column=1, sticky="ew", padx=4, pady=4)

        self.next_page_btn = ctk.CTkButton(cycle_bar, text="Next ▶", command=lambda: self._cycle_page(1))
        self.next_page_btn.grid(row=0, column=2, sticky="ew", padx=4, pady=4)

        self.nav_stage_btn = ctk.CTkButton(self.sidebar, text="Jump to Assets", command=lambda: self._open_page("Assets"))
        self.nav_stage_btn.grid(row=4, column=0, sticky="ew", padx=12, pady=4)

        self.sidebar_status = ctk.CTkLabel(self.sidebar, text="Chat stays visible.\nMenus stay compact.", justify="left")
        self.sidebar_status.grid(row=5, column=0, sticky="ew", padx=12, pady=(12, 6))

        self.raise_tool_btn = ctk.CTkButton(self.sidebar, text="Refresh View", command=self._refresh_now)
        self.raise_tool_btn.grid(row=6, column=0, sticky="ew", padx=12, pady=(0, 10))

        self.nav_buttons = {}
        self.nav_radial = None

    def _open_page(self, page: str):
        try:
            self.tools.set(page)
            if hasattr(self, "current_page_label"):
                self.current_page_label.configure(text=page)
            if hasattr(self, "nav_stage_btn"):
                if page == "Assets":
                    self.nav_stage_btn.configure(text="Jump to Settings", command=lambda: self._open_page("Settings"))
                elif page == "Settings":
                    self.nav_stage_btn.configure(text="Jump to Lore", command=lambda: self._open_page("Lore"))
                else:
                    self.nav_stage_btn.configure(text="Jump to Assets", command=lambda: self._open_page("Assets"))
        except Exception:
            return

    def _cycle_page(self, step: int):
        try:
            current = self.tools.get()
        except Exception:
            current = self.PAGES[0]
        try:
            idx = self.PAGES.index(current)
        except ValueError:
            idx = 0
        nxt = self.PAGES[(idx + step) % len(self.PAGES)]
        self._open_page(nxt)

    def _toggle_radial_nav(self):
        if getattr(self, "nav_radial", None) and self.nav_radial.winfo_exists():
            try:
                self.nav_radial.destroy()
            except Exception:
                pass
            self.nav_radial = None
            return

        self.nav_radial = tk.Toplevel(self)
        self.nav_radial.overrideredirect(True)
        self.nav_radial.attributes("-topmost", True)
        self.nav_radial.configure(bg="#050607")
        sx = self.sidebar.winfo_rootx() + 140
        sy = self.sidebar.winfo_rooty() + 160
        self.nav_radial.geometry(f"240x240+{sx}+{sy}")

        shell = ctk.CTkFrame(self.nav_radial, fg_color="#0a0d11", corner_radius=120, border_width=2, border_color="#4be2ff")
        shell.pack(fill="both", expand=True)
        center = ctk.CTkButton(shell, text="Close", width=70, height=34, command=self._toggle_radial_nav)
        center.place(relx=0.5, rely=0.5, anchor="center")

        radius = 84
        total = len(self.PAGES)
        for idx, page in enumerate(self.PAGES):
            angle = (-math.pi / 2.0) + ((2 * math.pi * idx) / total)
            x = 120 + math.cos(angle) * radius
            y = 120 + math.sin(angle) * radius
            btn = ctk.CTkButton(
                shell,
                text=page[:8],
                width=68,
                height=28,
                command=lambda p=page: (self._open_page(p), self._toggle_radial_nav()),
            )
            btn.place(x=x, y=y, anchor="center")

    def _build_chat_column(self):
        self.chat_col = ctk.CTkFrame(self)
        self.chat_col.grid(row=1, column=1, sticky="nsew", padx=(0, 8), pady=(0, 10))
        self.chat_col.grid_rowconfigure(1, weight=1, minsize=100)
        self.chat_col.grid_rowconfigure(2, weight=0)
        self.chat_col.grid_rowconfigure(3, weight=0)
        self.chat_col.grid_columnconfigure(0, weight=1)

        self.chat_title = ctk.CTkLabel(
            self.chat_col,
            text="Conversation",
            font=ctk.CTkFont(size=18, weight="bold"),
            anchor="w",
        )
        self.chat_title.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))

        self.chat_history = ctk.CTkTextbox(self.chat_col, activate_scrollbars=True, height=160)
        self.chat_history.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self.chat_history.insert("end", "Boot sequence engaged.\n")
        self.chat_history.configure(state="disabled")

        self.chat_toolbar = ctk.CTkFrame(self.chat_col)
        self.chat_toolbar.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))
        self.chat_toolbar.grid_columnconfigure(0, weight=1)

        self.quick_summary = ctk.CTkLabel(self.chat_toolbar, text="Status feed initializing…", anchor="w", justify="left")
        self.quick_summary.grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 2))

        self.chat_actions = ctk.CTkFrame(self.chat_toolbar)
        self.chat_actions.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 4))
        for idx in range(4):
            self.chat_actions.grid_columnconfigure(idx, weight=1)

        self.autospeak = ctk.CTkSwitch(
            self.chat_actions,
            text="Auto Speak",
            variable=self.autospeak_var,
            command=self._toggle_tts,
        )
        self.autospeak.grid(row=0, column=0, sticky="w", padx=6, pady=6)

        self.tts_status = ctk.CTkLabel(self.chat_actions, text=self.tts.status_text(), anchor="w")
        self.tts_status.grid(row=0, column=1, sticky="ew", padx=6, pady=6)

        self.speak_last_btn = ctk.CTkButton(self.chat_actions, text="Speak Last", command=self._speak_last)
        self.speak_last_btn.grid(row=0, column=2, sticky="ew", padx=6, pady=6)

        self.feed_btn = ctk.CTkButton(self.chat_actions, text="Feed Familiar", command=self._feed_pet)
        self.feed_btn.grid(row=0, column=3, sticky="ew", padx=6, pady=6)

        self.mic_btn = ctk.CTkButton(self.chat_actions, text="Dictate", command=self._dictate_chat)
        self.mic_btn.grid(row=1, column=0, sticky="ew", padx=6, pady=6)

        self.stt_status = ctk.CTkLabel(self.chat_actions, text=self.stt.status_text(), anchor="w")
        self.stt_status.grid(row=1, column=1, columnspan=3, sticky="ew", padx=6, pady=6)

        self.input_bar = ctk.CTkFrame(self.chat_col)
        self.input_bar.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 8))
        self.input_bar.grid_columnconfigure(0, weight=1)

        self.chat_input = ctk.CTkEntry(self.input_bar, placeholder_text="Talk to the node…")
        self.chat_input.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=8)
        self.chat_input.bind("<Return>", lambda _e: self._send_chat())

        self.send_btn = ctk.CTkButton(self.input_bar, text="Send", width=120, command=self._send_chat)
        self.send_btn.grid(row=0, column=1, sticky="e", pady=8)

    def _build_right_column(self):
        self.right_col = ctk.CTkFrame(self)
        self.right_col.grid(row=1, column=2, sticky="nsew", padx=(0, 10), pady=(0, 10))
        self.right_col.grid_rowconfigure(0, weight=0)
        self.right_col.grid_rowconfigure(1, weight=1)
        self.right_col.grid_columnconfigure(0, weight=1)

        self.companion = CompanionDock(self.right_col)
        self.companion.grid(row=0, column=0, sticky="ew", padx=0, pady=0)

        self.tools = ctk.CTkTabview(self.right_col)
        self.tools.grid(row=1, column=0, sticky="nsew", padx=0, pady=(4, 0))
        for page in self.PAGES:
            try:
                self.tools.add(page)
            except Exception:
                pass
        self.tools.set("Overview")

        self._build_overview_tab()
        self._build_inventory_tab()
        self._build_market_tab()
        self._build_progression_tab()
        self._build_mutation_tab()
        self._build_netmap_tab()
        self._build_worldmap_tab()
        self._build_cores_tab()
        self._build_social_tab()
        self._build_lore_tab()
        self._build_assets_tab()
        self._build_intelligence_tab()
        self._build_settings_tab()
        self._build_log_tab()

    def _make_list_panel(self, master, title: str):
        frame = ctk.CTkFrame(master)
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        title_label = ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=16, weight="bold"), anchor="w")
        title_label.pack(fill="x", padx=8, pady=(8, 4))

        body = ctk.CTkFrame(frame)
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=3, minsize=320)
        body.grid_columnconfigure(1, weight=4, minsize=420)

        listbox = tk.Listbox(body, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        listbox.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)

        detail = ctk.CTkTextbox(body)
        detail.grid(row=0, column=1, sticky="nsew", pady=0)

        return frame, listbox, detail

    def _build_overview_tab(self):
        tab = self.tools.tab("Overview")
        tab.grid_columnconfigure(0, weight=1)

        self.overview_box = ctk.CTkTextbox(tab)
        self.overview_box.pack(fill="both", expand=True, padx=8, pady=8)

    
    def _build_inventory_tab(self):
        tab = self.tools.tab("Inventory")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=0)
        tab.grid_columnconfigure(0, weight=1)

        body = ctk.CTkFrame(tab)
        body.grid(row=0, column=0, sticky="nsew", padx=8, pady=(8, 6))
        body.grid_rowconfigure(1, weight=1)
        body.grid_columnconfigure(0, weight=3, minsize=340)
        body.grid_columnconfigure(1, weight=4, minsize=430)

        ctk.CTkLabel(body, text="Inventory & Equipment", font=ctk.CTkFont(size=16, weight="bold"), anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="ew", padx=8, pady=(8, 4)
        )

        self.inventory_list = tk.Listbox(body, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.inventory_list.grid(row=1, column=0, sticky="nsew", padx=(8, 4), pady=(0, 8))
        self.inventory_list.bind("<<ListboxSelect>>", self._on_inventory_select)

        self.inventory_detail = ctk.CTkTextbox(body)
        self.inventory_detail.grid(row=1, column=1, sticky="nsew", padx=(4, 8), pady=(0, 8))

        actions = ctk.CTkFrame(tab)
        actions.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        for i in range(5):
            actions.grid_columnconfigure(i, weight=1)

        ctk.CTkButton(actions, text="Use / Equip", command=self._inventory_primary_action).grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Sell Selected", command=self._sell_inventory_item).grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Unequip All", command=self._unequip_all).grid(row=0, column=2, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Upgrade Capacity", command=self._upgrade_inventory).grid(row=0, column=3, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Refresh", command=self._refresh_now).grid(row=0, column=4, sticky="ew", padx=4, pady=4)

    def _build_market_tab(self):
        tab = self.tools.tab("Market")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=0)
        tab.grid_columnconfigure(0, weight=1)

        self.market_upper = ctk.CTkFrame(tab)
        self.market_upper.grid(row=0, column=0, sticky="nsew", padx=8, pady=(8, 6))
        self.market_upper.grid_rowconfigure(0, weight=1)
        self.market_upper.grid_columnconfigure(0, weight=2, minsize=240)
        self.market_upper.grid_columnconfigure(1, weight=2, minsize=260)
        self.market_upper.grid_columnconfigure(2, weight=2, minsize=220)

        self.market_left = ctk.CTkFrame(self.market_upper)
        self.market_left.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.market_left.grid_rowconfigure(1, weight=1)
        self.market_left.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self.market_left, text="Shop Inventory", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 0))
        self.shop_list = tk.Listbox(self.market_left, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.shop_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(6, 4))
        self.shop_list.bind("<<ListboxSelect>>", self._on_shop_select)
        self.shop_detail = ctk.CTkTextbox(self.market_left, height=96)
        self.shop_detail.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))

        self.market_center = ctk.CTkFrame(self.market_upper)
        self.market_center.grid(row=0, column=1, sticky="nsew", padx=4)
        self.market_center.grid_rowconfigure(1, weight=1)
        self.market_center.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self.market_center, text="Market Watchlist", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 0))
        self.market_list = tk.Listbox(self.market_center, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.market_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(6, 4))
        self.market_list.bind("<<ListboxSelect>>", self._on_market_select)
        self.market_detail = ctk.CTkTextbox(self.market_center, height=96)
        self.market_detail.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))

        self.market_right = ctk.CTkFrame(self.market_upper)
        self.market_right.grid(row=0, column=2, sticky="nsew", padx=(4, 0))
        self.market_right.grid_rowconfigure(1, weight=1)
        self.market_right.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self.market_right, text="Holdings", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 0))
        self.holdings_list = tk.Listbox(self.market_right, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.holdings_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(6, 4))
        self.holdings_list.bind("<<ListboxSelect>>", self._on_holding_select)
        self.holdings_detail = ctk.CTkTextbox(self.market_right, height=96)
        self.holdings_detail.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))

        self.market_controls = ctk.CTkFrame(tab)
        self.market_controls.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        for i in range(3):
            self.market_controls.grid_columnconfigure(i, weight=1)

        buttons = [
            ("Buy Shop Item", self._buy_shop_item),
            ("Reroll Shop", self._reroll_shop),
            ("Select Watchlist Ticker", self._select_market_ticker),
            ("Buy Selected Ticker", self._buy_market_ticker),
            ("Sell Selected Holding", self._sell_market_holding),
            ("Rotate Watchlist", self._rotate_market),
        ]
        for idx, (label, cmd) in enumerate(buttons):
            row, col = divmod(idx, 3)
            ctk.CTkButton(
                self.market_controls,
                text=label,
                command=cmd,
                height=32,
                font=ctk.CTkFont(size=11, weight="bold"),
            ).grid(row=row, column=col, sticky="ew", padx=4, pady=4)

    def _build_progression_tab(self):
        tab = self.tools.tab("Progression")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=3, minsize=360)
        tab.grid_columnconfigure(1, weight=2, minsize=260)

        left = ctk.CTkFrame(tab)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.grid_rowconfigure(3, weight=1)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left, text="Stats", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.progress_box = ctk.CTkTextbox(left, height=220)
        self.progress_box.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        skill_controls = ctk.CTkFrame(left)
        skill_controls.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 6))
        skill_controls.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(skill_controls, text="Skills", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", padx=4, pady=(2, 4))
        ctk.CTkButton(skill_controls, text="Upgrade Selected Skill", command=self._upgrade_skill).grid(row=0, column=1, sticky="e", padx=4, pady=(2, 4))

        self.skill_list = tk.Listbox(left, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.skill_list.grid(row=3, column=0, sticky="nsew", padx=8, pady=(0, 4))
        self.skill_list.bind("<<ListboxSelect>>", self._on_skill_select)

        self.skill_detail = ctk.CTkTextbox(left, height=118)
        self.skill_detail.grid(row=4, column=0, sticky="ew", padx=8, pady=(0, 8))

        right = ctk.CTkFrame(tab)
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.grid_rowconfigure(3, weight=1)
        right.grid_rowconfigure(7, weight=1)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right, text="Perks & Traits", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.perk_card = ctk.CTkTextbox(right, height=110)
        self.perk_card.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))

        perk_controls = ctk.CTkFrame(right)
        perk_controls.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 6))
        perk_controls.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(perk_controls, text="Unlock Selected Perk", command=self._unlock_selected_perk).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ctk.CTkButton(perk_controls, text="Resolve Selected Event", command=self._resolve_selected_event).grid(row=0, column=1, sticky="ew", padx=3, pady=3)

        self.perk_list = tk.Listbox(right, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.perk_list.grid(row=3, column=0, sticky="nsew", padx=8, pady=(0, 4))
        self.perk_list.bind("<<ListboxSelect>>", self._on_perk_select)

        self.perk_detail = ctk.CTkTextbox(right, height=120)
        self.perk_detail.grid(row=4, column=0, sticky="ew", padx=8, pady=(0, 8))

        ctk.CTkLabel(right, text="Familiar Visual Card", font=ctk.CTkFont(size=15, weight="bold")).grid(row=5, column=0, sticky="ew", padx=8, pady=(4, 4))
        self.pet_card = ctk.CTkTextbox(right, height=120)
        self.pet_card.grid(row=6, column=0, sticky="ew", padx=8, pady=(0, 8))

        fam_controls = ctk.CTkFrame(right)
        fam_controls.grid(row=7, column=0, sticky="ew", padx=8, pady=(0, 6))
        fam_controls.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(fam_controls, text="Feed Familiar", command=self._feed_pet).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ctk.CTkButton(fam_controls, text="Set Active Familiar", command=self._set_active_familiar).grid(row=0, column=1, sticky="ew", padx=3, pady=3)

        self.pet_list = tk.Listbox(right, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.pet_list.grid(row=8, column=0, sticky="nsew", padx=8, pady=(0, 4))
        self.pet_list.bind("<<ListboxSelect>>", self._on_pet_select)

        self.pet_detail = ctk.CTkTextbox(right, height=120)
        self.pet_detail.grid(row=9, column=0, sticky="ew", padx=8, pady=(0, 8))

    def _build_mutation_tab(self):
        try:
            self.tools.tab("Mutation")
        except Exception:
            try:
                self.tools.add("Mutation")
            except Exception:
                pass

        tab = self.tools.tab("Mutation")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(tab)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(left, text="Mutation Evolution Tree", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.mutation_box = ctk.CTkTextbox(left)
        self.mutation_box.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        right = ctk.CTkFrame(tab)
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(right, text="Unlocked Visual Slots", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.mutation_slots = tk.Listbox(right, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.mutation_slots.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 4))
        self.mutation_slots.bind("<<ListboxSelect>>", self._on_mutation_select)
        self.mutation_detail = ctk.CTkTextbox(right, height=160)
        self.mutation_detail.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))

    def _on_mutation_select(self, _evt=None):
        idx = self._selected_index(self.mutation_slots, "mutation_slots")
        items = self._list_caches.get("mutation_slots") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.mutation_detail, "Select a mutation slot.", "mutation_detail")
            return
        item = items[idx]
        lines = [
            item.get("title", "Unknown Mutation"),
            "",
            f"Status: {item.get('status', 'locked')}",
            f"Trigger: {item.get('trigger', 'unknown')}",
            f"Visual Effect: {item.get('effect', '')}",
            "",
            item.get("desc", ""),
        ]
        self._set_textbox(self.mutation_detail, "\n".join(lines), "mutation_detail")

    def _render_mutation_payload(self, snap):
        stats = getattr(snap, "stats", {}) or {}
        stage = stats.get("mutation_stage", "Dormant")
        unlocked_count = stats.get("mutation_count", 0)
        catalog = self._mutation_catalog()
        unlocked = set()
        # derive unlocked from count and likely order
        for entry in catalog[:max(0, int(unlocked_count))]:
            unlocked.add(entry["id"])
        tree_lines = [
            f"Mutation Stage: {stage}",
            f"Unlocked Slots: {unlocked_count}/{len(catalog)}",
            "",
            "Evolution Route",
        ]
        slot_rows = []
        slot_cards = []
        for entry in catalog:
            status = "UNLOCKED" if entry["id"] in unlocked else "LOCKED"
            tree_lines.append(f"[{'x' if entry['id'] in unlocked else ' '}] {entry['title']} — {entry['trigger']}")
            slot_rows.append(f"{entry['title']} • {status}")
            slot_cards.append({**entry, "status": status})
        self._list_caches["mutation_slots"] = slot_cards
        if hasattr(self, "mutation_box"):
            self._set_textbox(self.mutation_box, "\n".join(tree_lines), "mutation_box")
        if hasattr(self, "mutation_slots"):
            self._replace_listbox("mutation_slots", self.mutation_slots, slot_rows)
            if slot_cards:
                try:
                    self.mutation_slots.selection_clear(0, "end")
                    self.mutation_slots.selection_set(0)
                    self.mutation_slots.activate(0)
                except Exception:
                    pass
                self._on_mutation_select()

    def _build_netmap_tab(self):
        try:
            self.tools.tab("NetMap")
        except Exception:
            try:
                self.tools.add("NetMap")
            except Exception:
                pass

        tab = self.tools.tab("NetMap")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=5)
        tab.grid_columnconfigure(1, weight=4)

        left = ctk.CTkFrame(tab)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.grid_rowconfigure(2, weight=1)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left, text="Network District Map", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))

        server_bar = ctk.CTkFrame(left)
        server_bar.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))
        for i in range(5):
            server_bar.grid_columnconfigure(i, weight=1)

        symbols = ["Ω", "Α", "Β", "Ζ", "Σ", "Λ", "Φ", "Ψ", "Ξ", "Δ", "Θ", "Γ"]
        words = ["hidden", "forbidden", "rose", "garden", "poppy", "net", "model", "floppy", "cipher", "packet", "neon", "ghost", "kernel", "signal", "proxy", "vector", "glitch", "circuit", "socket", "daemon", "cache", "static", "quantum", "matrix", "chrome", "zero", "shard", "relay", "archive", "bloom", "vault", "thorn", "thread", "scar"]

        self.net_symbol_menu = ctk.CTkOptionMenu(server_bar, values=symbols)
        self.net_symbol_menu.grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        self.net_word1_menu = ctk.CTkOptionMenu(server_bar, values=words)
        self.net_word1_menu.grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        self.net_word2_menu = ctk.CTkOptionMenu(server_bar, values=words)
        self.net_word2_menu.grid(row=0, column=2, sticky="ew", padx=3, pady=3)
        self.net_word3_menu = ctk.CTkOptionMenu(server_bar, values=words)
        self.net_word3_menu.grid(row=0, column=3, sticky="ew", padx=3, pady=3)
        ctk.CTkButton(server_bar, text="Connect", command=self._connect_selected_server).grid(row=0, column=4, sticky="ew", padx=3, pady=3)

        self.netmap_box = ctk.CTkTextbox(left)
        self.netmap_box.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))

        right = ctk.CTkFrame(tab)
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.grid_rowconfigure(3, weight=1)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right, text="Available Server Nets", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.server_list = tk.Listbox(right, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False, height=7)
        self.server_list.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 4))
        self.server_list.bind("<<ListboxSelect>>", self._on_server_select)
        server_controls = ctk.CTkFrame(right)
        server_controls.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 4))
        server_controls.grid_columnconfigure((0,1), weight=1)
        ctk.CTkButton(server_controls, text="Connect Listed Net", command=self._connect_selected_listed_server).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ctk.CTkButton(server_controls, text="Refresh Routes", command=self._refresh_now).grid(row=0, column=1, sticky="ew", padx=3, pady=3)

        lower = ctk.CTkFrame(right)
        lower.grid(row=3, column=0, sticky="nsew", padx=8, pady=(0, 8))
        lower.grid_rowconfigure(1, weight=1)
        lower.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(lower, text="Mission Routes", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", pady=(0, 4))
        self.netmap_missions = tk.Listbox(lower, bg="#111318", fg="#e6e6e6", selectbackground="#1f6aa5", relief="flat", exportselection=False)
        self.netmap_missions.grid(row=1, column=0, sticky="nsew", pady=(0, 4))
        self.netmap_missions.bind("<<ListboxSelect>>", self._on_netmap_mission_select)
        controls = ctk.CTkFrame(lower)
        controls.grid(row=2, column=0, sticky="ew", pady=(0, 4))
        controls.grid_columnconfigure((0, 1, 2, 3), weight=1)
        ctk.CTkButton(controls, text="Launch Mission", command=self._launch_selected_mission).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ctk.CTkButton(controls, text="Diplomacy Op", command=lambda: self._run_faction_operation("diplomacy")).grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        ctk.CTkButton(controls, text="Pressure Op", command=lambda: self._run_faction_operation("pressure")).grid(row=0, column=2, sticky="ew", padx=3, pady=3)
        ctk.CTkButton(controls, text="Refresh Missions", command=self._refresh_now).grid(row=0, column=3, sticky="ew", padx=3, pady=3)
        self.netmap_detail = ctk.CTkTextbox(lower, height=180)
        self.netmap_detail.grid(row=3, column=0, sticky="ew")

        seed_map = {
            "current_zone": "relay_gate",
            "activity_title": "Boot Route",
            "zones": [
                {"id": "relay_gate", "title": "Relay Gate", "danger": 1, "reward": "friend signal", "lore": "Stable relay lanes where new routes are tested."},
                {"id": "archive_stacks", "title": "Archive Stacks", "danger": 2, "reward": "lore fragment", "lore": "Dust-heavy knowledge vaults full of damaged context."},
            ],
            "missions": [{"id": "boot", "title": "Boot // Scan Relay Traffic #1", "zone": "relay_gate", "risk": 1, "minutes": 15, "reward": "Trust + Intel", "theme": "recon", "flavor": "Boot route mission scaffold."}],
            "encounters": ["Boot route online.", "Server channel available."],
            "active_server": "Ω-hidden-net-model",
            "server_directory": [{"code": "Ω-hidden-net-model", "reputation": 1, "danger": 1}, {"code": "Ω-forbidden-rose-garden", "reputation": 2, "danger": 2}, {"code": "Ω-poppy-net-model", "reputation": 3, "danger": 3}],
        }
        self._render_netmap_payload(seed_map)

    def _on_netmap_mission_select(self, _evt=None):
        idx = self._selected_index(self.netmap_missions, "netmap_missions")
        items = self._list_caches.get("netmap_missions") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.netmap_detail, "Select a mission route.", "netmap_detail")
            return
        mission = items[idx]
        duration = f"{mission.get('minutes', '?')} minute mission"
        lines = [
            mission.get("title", "Unknown Mission"),
            "",
            f"Server: {mission.get('server_code', 'local-net')}",
            f"Zone: {mission.get('zone', '?')}",
            f"Risk: {mission.get('risk', '?')}",
            f"Duration: {duration}",
            f"Reward: {mission.get('reward', '?')}",
            f"Theme: {mission.get('theme', 'mission')}",
        ]
        subsites = mission.get("route_subsites", []) or []
        if subsites:
            lines.extend(["", "Route Sites"] + [f"- {s}" for s in subsites[:4]])
        if mission.get("sponsor") or mission.get("opposed"):
            lines.extend(["", "Faction Alignment", f"Sponsor: {mission.get('sponsor', 'Unknown')}", f"Opposed: {mission.get('opposed', 'Unknown')}", mission.get("faction_note", "")])
        lines.extend(["", mission.get("flavor", "Launch the mission to convert current activity into progression, credits, lore, or social growth.")])
        self._set_textbox(self.netmap_detail, "\n".join(lines), "netmap_detail")

    def _connect_selected_server(self):
        symbol = self.net_symbol_menu.get() if hasattr(self, "net_symbol_menu") else "Ω"
        w1 = self.net_word1_menu.get() if hasattr(self, "net_word1_menu") else "floppy"
        w2 = self.net_word2_menu.get() if hasattr(self, "net_word2_menu") else "signal"
        w3 = self.net_word3_menu.get() if hasattr(self, "net_word3_menu") else "garden"
        try:
            self.engine.connect_to_server(symbol, w1, w2, w3)
        except Exception:
            pass
        self._refresh_now()

    def _on_server_select(self, _evt=None):
        idx = self._selected_index(self.server_list, "servers")
        items = self._list_caches.get("servers") or []
        if idx is None or idx >= len(items):
            return
        code = items[idx].get("code", "")
        parts = code.split("-")
        if len(parts) >= 4:
            try:
                self.net_symbol_menu.set(parts[0])
                self.net_word1_menu.set(parts[1])
                self.net_word2_menu.set(parts[2])
                self.net_word3_menu.set(parts[3])
            except Exception:
                pass

    def _connect_selected_listed_server(self):
        idx = self._selected_index(self.server_list, "servers")
        items = self._list_caches.get("servers") or []
        if idx is None or idx >= len(items):
            return
        code = items[idx].get("code", "")
        parts = code.split("-")
        if len(parts) >= 4:
            try:
                self.engine.connect_to_server(parts[0], parts[1], parts[2], parts[3])
            except Exception:
                pass
            self._refresh_now()

    def _launch_selected_mission(self):
        idx = self._selected_index(self.netmap_missions, "netmap_missions")
        items = self._list_caches.get("netmap_missions") or []
        if idx is None or idx >= len(items):
            return
        mission_id = items[idx].get("id")
        if mission_id:
            try:
                self.engine.launch_mission(mission_id)
            except Exception:
                pass
            self._refresh_now()


    def _run_faction_operation(self, kind: str):
        try:
            self.engine.run_faction_operation(kind)
        except Exception:
            pass
        self._refresh_now()

    def _build_worldmap_tab(self):
        try:
            self.tools.tab("WorldMap")
        except Exception:
            try:
                self.tools.add("WorldMap")
            except Exception:
                pass

        tab = self.tools.tab("WorldMap")
        tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)

        left = ctk.CTkFrame(tab)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left, text="Internet World Map", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))

        self.worldmap_canvas = tk.Canvas(
            left,
            width=760,
            height=460,
            bg="#0b0f18",
            highlightthickness=1,
            highlightbackground="#22364f",
            bd=0,
            relief="flat",
        )
        self.worldmap_canvas.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.worldmap_canvas.bind("<Configure>", lambda _e: self._draw_worldmap())

        right = ctk.CTkFrame(tab)
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right, text="World Map Feed", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.worldmap_info = ctk.CTkTextbox(right, height=420)
        self.worldmap_info.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

        self._worldmap_current_zone = getattr(self, "_worldmap_current_zone", "relay_gate")
        self.after(80, self._draw_worldmap)

    def _draw_worldmap(self):
        if not hasattr(self, "worldmap_canvas"):
            return
        canvas = self.worldmap_canvas
        try:
            if not canvas.winfo_exists():
                return
        except Exception:
            return

        try:
            w = max(760, int(canvas.winfo_width() or 0))
            h = max(460, int(canvas.winfo_height() or 0))
        except Exception:
            w, h = 760, 460

        payload = getattr(self, "_worldmap_payload", {}) or {}
        active_server = payload.get("active_server", "Ω-floppy-signal-garden")
        current_zone = payload.get("current_zone", "relay_gate")
        active_area = payload.get("active_area", "Unknown Area")
        routes = list(payload.get("routes", []) or [])
        active_mission = dict(payload.get("active_mission", {}) or {})

        canvas.delete("all")
        canvas.create_rectangle(0, 0, w, h, fill="#09111b", outline="")
        for y in range(int(h * 0.56), h, 28):
            canvas.create_line(0, y, w, y, fill="#0f2334")
        for x in range(0, w, 46):
            canvas.create_line(x, int(h * 0.16), x, h, fill="#0d1e2d")

        # pseudo-3D platforms
        platforms = {
            "relay_gate": (int(w * 0.14), int(h * 0.28)),
            "archive_stacks": (int(w * 0.35), int(h * 0.24)),
            "bazaar_sprawl": (int(w * 0.63), int(h * 0.36)),
            "forge_lane": (int(w * 0.26), int(h * 0.70)),
            "ghost_sector": (int(w * 0.56), int(h * 0.72)),
            "hive_bridge": (int(w * 0.82), int(h * 0.20)),
        }
        zone_titles = {
            "relay_gate": "Relay Gate",
            "archive_stacks": "Archive Stacks",
            "bazaar_sprawl": "Bazaar Sprawl",
            "forge_lane": "Forge Lane",
            "ghost_sector": "Ghost Sector",
            "hive_bridge": "Hive Bridge",
        }
        edges = [
            ("relay_gate", "archive_stacks"),
            ("archive_stacks", "bazaar_sprawl"),
            ("archive_stacks", "forge_lane"),
            ("relay_gate", "hive_bridge"),
            ("hive_bridge", "bazaar_sprawl"),
            ("forge_lane", "ghost_sector"),
            ("bazaar_sprawl", "ghost_sector"),
        ]

        for a, b in edges:
            x1, y1 = platforms[a]
            x2, y2 = platforms[b]
            canvas.create_line(x1, y1, x2, y2, fill="#2b5b86", width=4)
            canvas.create_line(x1, y1 + 6, x2, y2 + 6, fill="#15324d", width=2)

        canvas.create_text(w // 2, 24, text="Internet World Map // Deep Net Overlay", fill="#b7e7ff", font=("Arial", 16, "bold"))
        canvas.create_text(w // 2, 48, text=f"Connected Net: {active_server}", fill="#8fd7ff", font=("Arial", 11, "bold"))
        canvas.create_text(w // 2, 68, text=f"Active Area: {active_area}", fill="#6bc4ff", font=("Arial", 10))

        for zone_id, (x, y) in platforms.items():
            active = zone_id == current_zone
            top = [x - 42, y, x, y - 22, x + 42, y, x, y + 22]
            side = [x + 42, y, x + 58, y + 18, x + 16, y + 40, x, y + 22]
            front = [x - 42, y, x, y + 22, x + 16, y + 40, x - 26, y + 18]
            canvas.create_polygon(front, fill="#10263a", outline="#18344f")
            canvas.create_polygon(side, fill="#17314a", outline="#214766")
            canvas.create_polygon(top, fill="#214d73" if active else "#173650", outline="#a9e4ff" if active else "#315a7b", width=2)
            if active:
                canvas.create_polygon([x - 54, y, x, y - 30, x + 54, y, x, y + 30], outline="#72d4ff")
            canvas.create_text(x, y + 54, text=zone_titles[zone_id], fill="#e6f6ff", font=("Arial", 10, "bold" if active else "normal"))

        # route markers
        for idx, route in enumerate(routes[:8]):
            if route.get("zone") not in platforms:
                continue
            zx, zy = platforms[route["zone"]]
            ox = ((idx % 3) - 1) * 16
            oy = 18 + (idx // 3) * 12
            mx, my = zx + ox, zy - oy
            canvas.create_polygon([mx, my - 8, mx + 8, my + 4, mx - 8, my + 4], fill="#ffb45d", outline="#ffd09d")
            canvas.create_text(mx, my - 14, text=str(route.get("depth", "?")), fill="#ffdca8", font=("Arial", 8))

        if active_mission and active_mission.get("zone") in platforms:
            zx, zy = platforms[active_mission["zone"]]
            canvas.create_oval(zx - 10, zy - 58, zx + 10, zy - 38, fill="#ff6677", outline="#ffd6dd")
            canvas.create_text(zx, zy - 72, text="MISSION", fill="#ffd6dd", font=("Arial", 8, "bold"))
            canvas.create_line(zx, zy - 38, zx, zy - 10, fill="#ff6677", width=2)

        # simple perspective labels
        canvas.create_text(int(w * 0.14), int(h * 0.88), text="Lower Relay Plane", fill="#395f7e", font=("Arial", 9))
        canvas.create_text(int(w * 0.84), int(h * 0.86), text="Outer Signal Horizon", fill="#395f7e", font=("Arial", 9))

    def _render_netmap_payload(self, netmap):
        zones = list(netmap.get("zones", []) or [])
        current_zone = netmap.get("current_zone", "relay_gate")
        encounters = list(netmap.get("encounters", []) or [])
        active_mission = dict(netmap.get("active_mission", {}) or {})
        mission_history = list(netmap.get("mission_history", []) or [])
        active_server = netmap.get("active_server", "Ω-floppy-signal-garden")
        active_server_danger = netmap.get("active_server_danger", "?")
        active_server_lore = netmap.get("active_server_lore", "")
        server_condition = dict(netmap.get("server_condition", {}) or {})
        districts = dict(netmap.get("districts", {}) or {})
        faction = dict(netmap.get("server_faction", {}) or {})
        global_event = dict(netmap.get("global_event", {}) or {})
        rival = dict(netmap.get("rival_node", {}) or {})
        faction_rep = dict(netmap.get("faction_rep", {}) or {})
        faction_ops = list(netmap.get("faction_ops", []) or [])
        faction_history = list(netmap.get("faction_history", []) or [])
        server_directory = list(netmap.get("server_directory", []) or [])

        net_lines = [
            "Node Operations Grid",
            f"Available Symbols: {len(netmap.get('symbols', []) or [])} • Available Words: {len(netmap.get('words', []) or [])} • Server Variations: {len(server_directory)}",
            "",
            f"Connected Net: {active_server}",
            f"Global Event: {global_event.get('title', 'Quiet Span')} • {global_event.get('effect', '')}",
            f"Dominant Faction: {faction.get('dominant', 'Unknown')} • {faction.get('doctrine', '')}",
            f"Rival Node: {rival.get('name', 'Unknown')} • {rival.get('intent', 'unknown')}",
            f"Server State: {server_condition.get('title', 'Stable Cycle')} • {server_condition.get('effect', '')}",
            f"Server Danger: {active_server_danger}",
            f"Current Zone: {current_zone}",
            f"Activity Feed: {netmap.get('activity_title', 'Idle Signal')}",
            "",
            "Net Doctrine",
            active_server_lore or "No doctrine loaded.",
            "",
            "Faction Reputation",
        ]
        for k, v in sorted(faction_rep.items()):
            net_lines.append(f"- {k}: {v}")
        if faction_ops:
            net_lines.extend(["", "Faction Operations"])
            for op in faction_ops[:3]:
                net_lines.append(
                    f"- {op.get('kind', 'op').title()}: {op.get('title', 'Operation')} • sponsor {op.get('sponsor', '?')} • cost {op.get('cost_credits', 0)}"
                )
        if faction_history:
            net_lines.extend(["", "Recent Faction History"])
            for row in faction_history[:4]:
                net_lines.append(f"- {row.get('title', 'Operation')} • {row.get('text', '')}")
        net_lines.extend(["", "District Control"])
        for zone_id, data in districts.items():
            net_lines.append(f"- {zone_id}: control {data.get('control', '?')}% • corruption {data.get('corruption', '?')}% • traffic {data.get('traffic', '?')} • stability {data.get('stability', '?')}%")
        net_lines.extend(["", "Districts"])
        for zone in zones:
            marker = "[ACTIVE]" if zone.get("id") == current_zone else "[ ]"
            net_lines.append(f"{marker} {zone.get('title', zone.get('id', '?'))} • danger {zone.get('danger', '?')} • {zone.get('reward', '')}")
            if zone.get("lore"):
                net_lines.append(f"    {zone.get('lore')}")
        if active_mission:
            rem = max(0, int(active_mission.get("ends_at", 0) - time.time()))
            net_lines.extend(["", "Active Mission", f"- {active_mission.get('title', 'Unknown')} • {rem // 60:02d}:{rem % 60:02d} remaining", f"- Reward: {active_mission.get('reward', '?')}", f"- Route: {active_mission.get('route_name', '?')}"])
        if encounters:
            net_lines.extend(["", "Sector Signals"] + [f"- {line}" for line in encounters[:8]])
        if mission_history:
            net_lines.extend(["", "Recent Mission History"] + [f"- {m.get('title', '?')} • {m.get('zone', '?')} • {m.get('server_code','local-net')}" for m in mission_history[-4:]])
        if hasattr(self, "netmap_box"):
            self._set_textbox(self.netmap_box, "\n".join(net_lines), "netmap_box")

        self._list_caches["servers"] = server_directory
        server_rows = []
        combo_count = len(server_directory)
        server_rows.append(f"[CATALOG] {combo_count} available server combinations loaded")
        for row in server_directory[:160]:
            code = row.get("code", "server")
            mark = " [CONNECTED]" if code == active_server else ""
            server_rows.append(f"{code}{mark} • rep {row.get('reputation', 1)} • danger {row.get('danger', 1)}")
        if hasattr(self, "server_list"):
            changed = self._replace_listbox("servers", self.server_list, server_rows)
            if changed:
                sel = self._restore_selection("servers", self.server_list, len(server_rows))
                if sel is None and server_rows:
                    try:
                        self.server_list.selection_clear(0, "end")
                        self.server_list.selection_set(0)
                        self.server_list.activate(0)
                    except Exception:
                        pass


        missions = list(netmap.get("missions", []) or [])
        self._list_caches["netmap_missions"] = missions
        mission_rows = [f"{m.get('title', 'Mission')} • {m.get('server_code','local-net')} • risk {m.get('risk', '?')} • {m.get('minutes', '?')}m" for m in missions]
        if hasattr(self, "netmap_missions"):
            changed = self._replace_listbox("netmap_missions", self.netmap_missions, mission_rows)
            sel = self._restore_selection("netmap_missions", self.netmap_missions, len(mission_rows)) if changed else self._selected_index(self.netmap_missions, "netmap_missions")
            if sel is None and mission_rows:
                try:
                    self.netmap_missions.selection_clear(0, "end")
                    self.netmap_missions.selection_set(0)
                    self.netmap_missions.activate(0)
                    self._selected_rows["netmap_missions"] = 0
                    sel = 0
                except Exception:
                    pass
            if sel is not None and missions:
                self._on_netmap_mission_select()
            elif hasattr(self, "netmap_detail"):
                self._set_textbox(self.netmap_detail, "No mission routes detected yet.", "netmap_detail")

    def _render_worldmap_payload(self, netmap):
        self._worldmap_payload = dict(netmap or {})
        self._worldmap_current_zone = self._worldmap_payload.get("current_zone", "relay_gate")
        try:
            self._draw_worldmap()
        except Exception:
            pass
        condition = dict(self._worldmap_payload.get("server_condition", {}) or {})
        districts = dict(self._worldmap_payload.get("districts", {}) or {})
        faction = dict(self._worldmap_payload.get("server_faction", {}) or {})
        global_event = dict(self._worldmap_payload.get("global_event", {}) or {})
        rival = dict(self._worldmap_payload.get("rival_node", {}) or {})
        lines = [
            f"Connected Net: {self._worldmap_payload.get('active_server', 'unknown-net')}",
            f"Global Event: {global_event.get('title', 'Quiet Span')} • {global_event.get('effect', '')}",
            f"Dominant Faction: {faction.get('dominant', 'Unknown')} • {faction.get('doctrine', '')}",
            f"Rival Node: {rival.get('name', 'Unknown')} • {rival.get('intent', 'unknown')}",
            f"Server State: {condition.get('title', 'Stable Cycle')} • {condition.get('effect', '')}",
            f"Server Danger: {self._worldmap_payload.get('active_server_danger', '?')} (hourly cycle)",
            f"Current Zone: {self._worldmap_payload.get('current_zone', 'relay_gate')}",
            f"Active Area: {self._worldmap_payload.get('active_area', 'unknown-area')}",
            "",
            "Symbol Doctrine",
            self._worldmap_payload.get('active_server_lore', 'No doctrine loaded.'),
            "",
            "District Metrics",
        ]
        for zone_id, data in districts.items():
            lines.append(f"- {zone_id}: control {data.get('control', '?')}% • corruption {data.get('corruption', '?')}% • traffic {data.get('traffic', '?')} • stability {data.get('stability', '?')}%")
        lines.extend(["", "Route Scan"])
        for route in list(self._worldmap_payload.get("routes", []) or [])[:8]:
            lines.append(f"- {route.get('name', 'route')} • danger {route.get('danger', '?')} • depth {route.get('depth', '?')}")
            if route.get("lore"):
                lines.append(f"    {route.get('lore')}")
        active_mission = dict(self._worldmap_payload.get("active_mission", {}) or {})
        if active_mission:
            rem = max(0, int(active_mission.get("ends_at", 0) - time.time()))
            lines.extend(["", "Active Mission", f"- {active_mission.get('title', 'Unknown')}", f"- Server: {active_mission.get('server_code', self._worldmap_payload.get('active_server', 'unknown-net'))}", f"- Route: {active_mission.get('route_name', self._worldmap_payload.get('active_area', 'unknown-area'))}", f"- ETA: {rem // 60:02d}:{rem % 60:02d}"])
        encounters = list(self._worldmap_payload.get("encounter_log", []) or [])
        if encounters:
            lines.extend(["", "Recent Encounters"] + [f"- {e.get('text', '')}" for e in encounters[-5:]])
        if hasattr(self, "worldmap_info"):
            self._set_textbox(self.worldmap_info, "\n".join(lines), "worldmap_info")

    def _build_cores_tab(self):
        tab = self.tools.tab("Cores")
        self.cores_frame, self.core_list, self.core_detail = self._make_list_panel(tab, "Personality Cores")
        self.core_list.bind("<<ListboxSelect>>", self._on_core_select)

        controls = ctk.CTkFrame(self.cores_frame)
        controls.pack(fill="x", padx=8, pady=(0, 8))
        controls.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(controls, text="Set Active Core", command=self._set_active_core).grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Refresh", command=self._refresh_now).grid(row=0, column=1, sticky="ew", padx=4, pady=4)

    def _build_social_tab(self):
        tab = self.tools.tab("Social")
        self.social_frame, self.social_list, self.social_detail = self._make_list_panel(tab, "Hive Network")
        self.social_list.bind("<<ListboxSelect>>", self._on_social_select)

        controls = ctk.CTkFrame(self.social_frame)
        controls.pack(fill="x", padx=8, pady=(0, 8))
        for i in range(4):
            controls.grid_columnconfigure(i, weight=1)

        ctk.CTkLabel(controls, text="Add Friend Code:").grid(row=0, column=0, padx=(4, 8), pady=4, sticky="w")
        self.friend_code_entry = ctk.CTkEntry(controls, placeholder_text="IMP-XXXX")
        self.friend_code_entry.grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Add", command=self._add_friend).grid(row=0, column=2, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Refresh", command=self._refresh_now).grid(row=0, column=3, sticky="ew", padx=4, pady=4)

        ctk.CTkButton(controls, text="Export Packet", command=self._export_packet).grid(row=1, column=1, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Import Packet", command=self._import_packet).grid(row=1, column=2, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Simulate Echo", command=self._simulate_social_echo).grid(row=1, column=3, sticky="ew", padx=4, pady=4)

        privacy = ctk.CTkFrame(self.social_frame)
        privacy.pack(fill="x", padx=8, pady=(0, 8))
        for i in range(4):
            privacy.grid_columnconfigure(i, weight=1)
        ctk.CTkLabel(privacy, text="Packet Privacy", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", padx=6, pady=(6, 2))
        self.social_privacy_vars = {
            "share_core": tk.BooleanVar(value=True),
            "share_pet": tk.BooleanVar(value=True),
            "share_stats": tk.BooleanVar(value=False),
            "allow_mood_sync": tk.BooleanVar(value=True),
        }
        toggles = [
            ("Share Core", "share_core", 1, 0),
            ("Share Familiar", "share_pet", 1, 1),
            ("Share Stats", "share_stats", 1, 2),
            ("Allow Mood Sync", "allow_mood_sync", 1, 3),
        ]
        for label, key, row, col in toggles:
            ctk.CTkSwitch(
                privacy,
                text=label,
                variable=self.social_privacy_vars[key],
                command=lambda k=key: self._toggle_social_privacy(k),
            ).grid(row=row, column=col, sticky="w", padx=6, pady=(2, 6))

    def _build_lore_tab(self):
        tab = self.tools.tab("Lore")
        self.lore_frame, self.lore_list, self.lore_detail = self._make_list_panel(tab, "Codex, Lore & Achievements")
        self.lore_list.bind("<<ListboxSelect>>", self._on_lore_select)

        controls = ctk.CTkFrame(self.lore_frame)
        controls.pack(fill="x", padx=8, pady=(0, 8))
        for i in range(4):
            controls.grid_columnconfigure(i, weight=1)
        ctk.CTkLabel(controls, text="Filter").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.lore_filter_menu = ctk.CTkOptionMenu(
            controls,
            values=["All", "Codex Category", "Codex", "Lore", "Achievement", "Encounter Archive", "Corruption Archive", "Perk Archive"],
            command=lambda _v: self._refresh_now(),
        )
        self.lore_filter_menu.grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Refresh Codex", command=self._refresh_now).grid(row=0, column=2, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Archive Encounter", command=self._archive_current_encounter).grid(row=0, column=3, sticky="ew", padx=4, pady=4)

    def _build_assets_tab(self):
        tab = self.tools.tab("Assets")
        self.assets_frame, self.asset_list, self.asset_detail = self._make_list_panel(tab, "Assets")
        self.asset_list.bind("<<ListboxSelect>>", self._on_asset_select)
        controls = ctk.CTkFrame(self.assets_frame)
        controls.pack(fill="x", padx=8, pady=(0, 8))
        controls.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(controls, text="Reload Manifest", command=self._reload_assets).grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(controls, text="Open Settings", command=lambda: self._open_page("Settings")).grid(row=0, column=1, sticky="ew", padx=4, pady=4)


    def _build_intelligence_tab(self):
        tab = self.tools.tab("Intelligence")
        tab.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(tab)
        header.pack(fill="x", padx=8, pady=(8, 6))
        header.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(header, text="Intelligence Dashboard", font=ctk.CTkFont(size=16, weight="bold"), anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(8, 2)
        )
        ctk.CTkLabel(
            header,
            text="Track indexed repositories, assimilated knowledge, memory growth, dialogue evolution, and automation at a glance.",
            anchor="w",
            justify="left",
        ).grid(row=1, column=0, columnspan=4, sticky="ew", padx=8, pady=(0, 8))

        self.intel_query_entry = ctk.CTkEntry(header, placeholder_text="speech to text python, gguf, koboldcpp...")
        self.intel_query_entry.grid(row=2, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 6))
        self.intel_repo_entry = ctk.CTkEntry(header, placeholder_text="LostRuins/koboldcpp")
        self.intel_repo_entry.grid(row=2, column=2, sticky="ew", padx=4, pady=(0, 6))
        self.intel_core_entry = ctk.CTkEntry(header, placeholder_text="Scientist")
        self.intel_core_entry.grid(row=2, column=3, sticky="ew", padx=4, pady=(0, 6))
        self.intel_watch_source = ctk.CTkOptionMenu(header, values=["github", "huggingface"])
        self.intel_watch_source.set("github")
        self.intel_watch_source.grid(row=3, column=0, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(header, text="Scan GitHub", command=lambda: self._run_intel_command("/scan github " + self._intelligence_query_value("local llm python"))).grid(row=3, column=1, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(header, text="Scan Hugging Face", command=lambda: self._run_intel_command("/scan huggingface " + self._intelligence_query_value("gguf"))).grid(row=3, column=2, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(header, text="Auto Run Now", command=lambda: self._run_intel_command("/auto run")).grid(row=3, column=3, sticky="ew", padx=4, pady=(0, 8))

        automation = ctk.CTkFrame(tab)
        automation.pack(fill="x", padx=8, pady=(0, 6))
        automation.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.intel_auto_status_label = ctk.CTkLabel(automation, text="Automation: OFF", anchor="w", justify="left")
        self.intel_auto_status_label.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.intel_auto_meta_label = ctk.CTkLabel(automation, text="Last run: Never • Next: disabled", anchor="w", justify="left")
        self.intel_auto_meta_label.grid(row=0, column=1, columnspan=3, sticky="ew", padx=8, pady=(8, 4))
        self.intel_auto_toggle_button = ctk.CTkButton(automation, text="Enable Automation", command=self._toggle_intelligence_automation)
        self.intel_auto_toggle_button.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(automation, text="Disable Automation", command=self._disable_intelligence_automation).grid(row=1, column=1, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(automation, text="Auto Run Now", command=lambda: self._run_intel_command("/auto run")).grid(row=1, column=2, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(automation, text="Refresh Status", command=self._refresh_intelligence_dashboard).grid(row=1, column=3, sticky="ew", padx=4, pady=(0, 8))

        actions = ctk.CTkFrame(tab)
        actions.pack(fill="x", padx=8, pady=(0, 6))
        for i in range(4):
            actions.grid_columnconfigure(i, weight=1)
        ctk.CTkButton(actions, text="Refresh Dashboard", command=self._refresh_intelligence_dashboard).grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Ingest Repository", command=self._intelligence_ingest_repo).grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Ingest Top 3", command=lambda: self._run_intel_command("/repos ingest-top 3")).grid(row=0, column=2, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Add Watch", command=self._intelligence_add_watch).grid(row=0, column=3, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Evolve Core", command=self._intelligence_evolve_core).grid(row=1, column=0, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Build Brain", command=lambda: self._run_intel_command("/brain refresh")).grid(row=1, column=1, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Brain Search", command=self._intelligence_brain_search).grid(row=1, column=2, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Related", command=self._intelligence_brain_related).grid(row=1, column=3, sticky="ew", padx=4, pady=4)

        repo_paths = ctk.CTkFrame(tab)
        repo_paths.pack(fill="x", padx=8, pady=(0, 6))
        for i in range(4):
            repo_paths.grid_columnconfigure(i, weight=1)
        ctk.CTkLabel(repo_paths, text="Repository Roots + Source Control", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(row=0, column=0, columnspan=4, sticky="ew", padx=8, pady=(8, 2))
        self.repo_root_entry = ctk.CTkEntry(repo_paths, placeholder_text="Extra repo folder path (another SSD is fine)")
        self.repo_root_entry.grid(row=1, column=0, columnspan=3, sticky="ew", padx=4, pady=(0, 6))
        ctk.CTkButton(repo_paths, text="Browse Folder", command=self._browse_repo_root).grid(row=1, column=3, sticky="ew", padx=4, pady=(0, 6))

        self.repo_source_entry = ctk.CTkEntry(repo_paths, placeholder_text="Repo URL to download / track")
        self.repo_source_entry.grid(row=2, column=0, columnspan=3, sticky="ew", padx=4, pady=(0, 6))
        self.repo_source_entry.insert(0, "https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive")
        ctk.CTkButton(repo_paths, text="Track Source", command=self._import_repo_target).grid(row=2, column=3, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkButton(repo_paths, text="Add Repo Root", command=self._add_repo_root).grid(row=3, column=0, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Set Active Repo Root", command=self._set_active_repo_root).grid(row=3, column=1, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Download Repo", command=self._download_repo_target).grid(row=3, column=2, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Refresh Repo Roots", command=self._refresh_intelligence_dashboard).grid(row=3, column=3, sticky="ew", padx=4, pady=(0, 8))

        self.repo_downloaded_menu = ctk.CTkOptionMenu(repo_paths, values=["<none>"])
        self.repo_downloaded_menu.grid(row=4, column=0, columnspan=3, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Use Selected Download", command=self._use_selected_downloaded_repo).grid(row=4, column=3, sticky="ew", padx=4, pady=(0, 8))

        ctk.CTkLabel(repo_paths, text="Native GGUF Models", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(row=5, column=0, columnspan=4, sticky="ew", padx=8, pady=(4, 2))
        self.gguf_model_menu = ctk.CTkOptionMenu(repo_paths, values=["<none>"])
        self.gguf_model_menu.grid(row=6, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 8))
        self.gguf_repo_menu = ctk.CTkOptionMenu(repo_paths, values=["<none>"])
        self.gguf_repo_menu.grid(row=6, column=2, columnspan=2, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Refresh Libraries", command=self._refresh_native_gguf_assets).grid(row=7, column=0, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Use Selected GGUF", command=self._use_selected_gguf_model).grid(row=7, column=1, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Use Selected Repo", command=self._use_selected_native_repo).grid(row=7, column=2, sticky="ew", padx=4, pady=(0, 8))
        ctk.CTkButton(repo_paths, text="Load Native Model", command=self._load_selected_native_gguf).grid(row=7, column=3, sticky="ew", padx=4, pady=(0, 8))

        self.intel_cards_frame = ctk.CTkFrame(tab)
        self.intel_cards_frame.pack(fill="x", padx=8, pady=(0, 6))
        self.intel_card_labels = []
        for col in range(6):
            self.intel_cards_frame.grid_columnconfigure(col, weight=1)
            card = ctk.CTkFrame(self.intel_cards_frame)
            card.grid(row=0, column=col, sticky="nsew", padx=4, pady=4)
            card.grid_columnconfigure(0, weight=1)
            title = ctk.CTkLabel(card, text="—", font=ctk.CTkFont(size=12, weight="bold"), anchor="w")
            title.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 2))
            value = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(size=18, weight="bold"), anchor="w")
            value.grid(row=1, column=0, sticky="ew", padx=8, pady=0)
            detail = ctk.CTkLabel(card, text="", anchor="w", justify="left", wraplength=200)
            detail.grid(row=2, column=0, sticky="ew", padx=8, pady=(2, 8))
            self.intel_card_labels.append((title, value, detail))

        grid = ctk.CTkFrame(tab)
        grid.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        grid.grid_rowconfigure((0, 1), weight=1)
        grid.grid_columnconfigure((0, 1, 2), weight=1)

        def _panel(parent, row, col, title_text):
            panel = ctk.CTkFrame(parent)
            panel.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)
            panel.grid_rowconfigure(1, weight=1)
            panel.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(panel, text=title_text, font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
            box = ctk.CTkTextbox(panel, height=140)
            box.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
            return box

        self.intel_overview_box = _panel(grid, 0, 0, "Overview")
        self.intel_watches_box = _panel(grid, 0, 1, "Watch Queries")
        self.intel_topics_box = _panel(grid, 0, 2, "Top Memory Topics")
        self.intel_recent_repo_box = _panel(grid, 1, 0, "Recent Indexed Repositories")
        self.intel_imported_box = _panel(grid, 1, 1, "Recent Assimilated Repositories")
        self.intel_plugins_box = _panel(grid, 1, 2, "Plugins + Facts")

        self._refresh_intelligence_dashboard()



    def _browse_repo_root(self):
        try:
            path = filedialog.askdirectory(title="Choose Repository Root")
            if path:
                self.repo_root_entry.delete(0, "end")
                self.repo_root_entry.insert(0, path)
        except Exception:
            pass

    def _add_repo_root(self):
        path = (self.repo_root_entry.get().strip() if hasattr(self, "repo_root_entry") else "")
        if not path or not hasattr(self.engine, "connectors"):
            return
        try:
            self.engine.connectors.add_repo_root(path)
            self._refresh_intelligence_dashboard()
        except Exception:
            pass

    def _set_active_repo_root(self):
        path = (self.repo_root_entry.get().strip() if hasattr(self, "repo_root_entry") else "")
        if not path or not hasattr(self.engine, "connectors"):
            return
        try:
            self.engine.connectors.set_active_repo_root(path)
            self._refresh_intelligence_dashboard()
        except Exception:
            pass

    def _import_repo_target(self):
        target = (self.repo_source_entry.get().strip() if hasattr(self, "repo_source_entry") and self.repo_source_entry.get().strip() else (self.intel_repo_entry.get().strip() if hasattr(self, "intel_repo_entry") else ""))
        if not target or not hasattr(self.engine, "connectors"):
            return
        try:
            self.engine.connectors.add_repo_source(target)
            self._refresh_intelligence_dashboard()
        except Exception:
            pass



    def _download_repo_target(self):
        target = (self.repo_source_entry.get().strip() if hasattr(self, "repo_source_entry") else "")
        if not target or not hasattr(self.engine, "download_repository"):
            return
        try:
            ok, payload = self.engine.download_repository(target)
            msg = (payload or {}).get("message", "Download attempted.")
            if hasattr(self, "log_box"):
                self._append_log(msg)
            self._refresh_intelligence_dashboard()
        except Exception as exc:
            try:
                self._append_log(f"Repo download error: {exc}")
            except Exception:
                pass

    def _use_selected_downloaded_repo(self):
        if not hasattr(self, "repo_downloaded_menu") or not hasattr(self.engine, "select_repository_folder"):
            return
        selected = (self.repo_downloaded_menu.get() or "").strip()
        if not selected or selected == "<none>":
            return
        try:
            self.engine.select_repository_folder(selected)
            self._refresh_intelligence_dashboard()
        except Exception as exc:
            try:
                self._append_log(f"Repo select error: {exc}")
            except Exception:
                pass


    def _refresh_native_gguf_assets(self):
        try:
            ok, payload = self.engine.list_native_gguf_assets()
            models = [row.get("path", "") for row in (payload or {}).get("models", [])] or ["<none>"]
            repos = [row.get("path", "") for row in (payload or {}).get("repositories", [])] or ["<none>"]
            if hasattr(self, "gguf_model_menu"):
                self.gguf_model_menu.configure(values=models)
                self.gguf_model_menu.set(models[0])
            if hasattr(self, "gguf_repo_menu"):
                self.gguf_repo_menu.configure(values=repos)
                self.gguf_repo_menu.set(repos[0])
            if hasattr(self, "gguf_models_root_entry"):
                self.gguf_models_root_entry.delete(0, "end")
                self.gguf_models_root_entry.insert(0, (payload or {}).get("config", {}).get("models_root", ""))
            self._refresh_intelligence_dashboard()
        except Exception as exc:
            try:
                self._append_log(f"GGUF refresh error: {exc}")
            except Exception:
                pass

    def _use_selected_gguf_model(self):
        try:
            selected = (self.gguf_model_menu.get() if hasattr(self, "gguf_model_menu") else "").strip()
            if not selected or selected == "<none>":
                return
            self.engine.select_native_gguf_model(selected)
            if hasattr(self, "gguf_selected_model_entry"):
                self.gguf_selected_model_entry.delete(0, "end")
                self.gguf_selected_model_entry.insert(0, selected)
            self.llm_provider_menu.set("native_gguf")
            self._save_connectors()
        except Exception as exc:
            try:
                self._append_log(f"GGUF select error: {exc}")
            except Exception:
                pass

    def _use_selected_native_repo(self):
        try:
            selected = (self.gguf_repo_menu.get() if hasattr(self, "gguf_repo_menu") else "").strip()
            if not selected or selected == "<none>":
                return
            self.engine.select_native_repository(selected)
            self._refresh_intelligence_dashboard()
        except Exception as exc:
            try:
                self._append_log(f"Repo select error: {exc}")
            except Exception:
                pass

    def _load_selected_native_gguf(self):
        try:
            ok, payload = self.engine.load_native_gguf()
            msg = (payload or {}).get("message", "Native GGUF load attempted.")
            self._append_log(msg)
            self._refresh_intelligence_dashboard()
        except Exception as exc:
            try:
                self._append_log(f"GGUF load error: {exc}")
            except Exception:
                pass

    def _build_settings_tab(self):
        tab = self.tools.tab("Settings")
        tab.grid_columnconfigure(0, weight=1)

        self.settings_box = ctk.CTkTextbox(tab, height=180)
        self.settings_box.pack(fill="both", expand=True, padx=8, pady=(8, 8))

        save_frame = ctk.CTkFrame(tab)
        save_frame.pack(fill="x", padx=8, pady=(0, 8))
        save_frame.grid_columnconfigure((0,1,2,3), weight=1)
        ctk.CTkLabel(save_frame, text="Save Slots", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", padx=4, pady=(6,4))
        self.save_slot_menu = ctk.CTkOptionMenu(save_frame, values=["1","2","3","4"])
        self.save_slot_menu.grid(row=0, column=1, sticky="ew", padx=4, pady=(6,4))
        ctk.CTkButton(save_frame, text="Load Slot", command=self._load_selected_slot).grid(row=0, column=2, sticky="ew", padx=4, pady=(6,4))
        ctk.CTkButton(save_frame, text="New / Reset Slot", command=self._reset_selected_slot).grid(row=0, column=3, sticky="ew", padx=4, pady=(6,4))
        ctk.CTkButton(save_frame, text="Save Current Slot", command=self._save_current_slot).grid(row=1, column=1, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(save_frame, text="Refresh Slot List", command=self._refresh_save_slots).grid(row=1, column=2, sticky="ew", padx=4, pady=4)

        form = ctk.CTkFrame(tab)
        form.pack(fill="x", padx=8, pady=(0, 8))
        for i in range(4):
            form.grid_columnconfigure(i, weight=1)

        ctk.CTkLabel(form, text="Discord Token").grid(row=0, column=0, sticky="w", padx=4, pady=(6, 2))
        self.discord_token_entry = ctk.CTkEntry(form)
        self.discord_token_entry.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="Stream URL").grid(row=0, column=1, sticky="w", padx=4, pady=(6, 2))
        self.stream_url_entry = ctk.CTkEntry(form)
        self.stream_url_entry.grid(row=1, column=1, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="OpenAI API Key").grid(row=0, column=2, sticky="w", padx=4, pady=(6, 2))
        self.openai_key_entry = ctk.CTkEntry(form, show="*")
        self.openai_key_entry.grid(row=1, column=2, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="GitHub Org").grid(row=0, column=3, sticky="w", padx=4, pady=(6, 2))
        self.github_org_entry = ctk.CTkEntry(form)
        self.github_org_entry.grid(row=1, column=3, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="Browser Mode").grid(row=2, column=0, sticky="w", padx=4, pady=(6, 2))
        self.browser_mode = ctk.CTkOptionMenu(form, values=["off", "manual", "watch"])
        self.browser_mode.grid(row=3, column=0, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="Speech Input").grid(row=2, column=1, sticky="w", padx=4, pady=(6, 2))
        self.stt_mode = ctk.CTkOptionMenu(form, values=["off", "local", "openai"])
        self.stt_mode.grid(row=3, column=1, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="GitHub Repo").grid(row=2, column=2, sticky="w", padx=4, pady=(6, 2))
        self.github_repo_entry = ctk.CTkEntry(form)
        self.github_repo_entry.grid(row=3, column=2, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="Bridge Host").grid(row=2, column=3, sticky="w", padx=4, pady=(6, 2))
        self.bridge_host_entry = ctk.CTkEntry(form)
        self.bridge_host_entry.grid(row=3, column=3, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="Bridge Port").grid(row=4, column=0, sticky="w", padx=4, pady=(6, 2))
        self.bridge_port_entry = ctk.CTkEntry(form)
        self.bridge_port_entry.grid(row=5, column=0, sticky="ew", padx=4, pady=(0, 6))


        ctk.CTkLabel(form, text="Dialogue Repo Path").grid(row=4, column=1, sticky="w", padx=4, pady=(6, 2))
        self.dialogue_repo_path_entry = ctk.CTkEntry(form)
        self.dialogue_repo_path_entry.grid(row=5, column=1, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="Dialogue Repo Source").grid(row=4, column=2, sticky="w", padx=4, pady=(6, 2))
        self.dialogue_repo_source_entry = ctk.CTkEntry(form)
        self.dialogue_repo_source_entry.grid(row=5, column=2, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(form, text="Vosk Model Path").grid(row=4, column=3, sticky="w", padx=4, pady=(6, 2))
        self.stt_model_path_entry = ctk.CTkEntry(form)
        self.stt_model_path_entry.grid(row=5, column=3, sticky="ew", padx=4, pady=(0, 6))

        voice_frame = ctk.CTkFrame(tab)
        voice_frame.pack(fill="x", padx=8, pady=(0, 8))
        for i in range(5):
            voice_frame.grid_columnconfigure(i, weight=1)
        ctk.CTkLabel(voice_frame, text="Voice").grid(row=0, column=0, sticky="w", padx=4, pady=(6, 2))
        self.voice_name_entry = ctk.CTkEntry(voice_frame)
        self.voice_name_entry.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 6))
        ctk.CTkLabel(voice_frame, text="TTS Rate").grid(row=0, column=1, sticky="w", padx=4, pady=(6, 2))
        self.tts_rate_entry = ctk.CTkEntry(voice_frame)
        self.tts_rate_entry.grid(row=1, column=1, sticky="ew", padx=4, pady=(0, 6))
        ctk.CTkLabel(voice_frame, text="TTS Volume").grid(row=0, column=2, sticky="w", padx=4, pady=(6, 2))
        self.tts_volume_entry = ctk.CTkEntry(voice_frame)
        self.tts_volume_entry.grid(row=1, column=2, sticky="ew", padx=4, pady=(0, 6))
        ctk.CTkButton(voice_frame, text="Apply Voice", command=self._apply_voice_settings).grid(row=1, column=3, sticky="ew", padx=4, pady=(0, 6))
        ctk.CTkButton(voice_frame, text="Test Voice", command=self._speak_last).grid(row=1, column=4, sticky="ew", padx=4, pady=(0, 6))

        actions = ctk.CTkFrame(tab)
        actions.pack(fill="x", padx=8, pady=(0, 8))
        for i in range(2):
            actions.grid_columnconfigure(i, weight=1)
        ctk.CTkButton(actions, text="Save Connector Settings", command=self._save_connectors).grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ctk.CTkButton(actions, text="Refresh Settings", command=self._refresh_now).grid(row=0, column=1, sticky="ew", padx=4, pady=4)

        self._build_settings_command_center(tab)

    def _build_settings_command_center(self, tab):
        shell = ctk.CTkFrame(tab)
        shell.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        shell.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(shell, text="Automation + Command Center", font=ctk.CTkFont(size=16, weight="bold"), anchor="w")
        title.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))

        desc = ctk.CTkLabel(
            shell,
            text="Use buttons and toggles instead of remembering slash commands. The output from each action appears below.",
            anchor="w",
            justify="left",
        )
        desc.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))

        self.settings_command_center = ctk.CTkScrollableFrame(shell, height=340)
        self.settings_command_center.grid(row=2, column=0, sticky="nsew", padx=0, pady=0)
        self.settings_command_center.grid_columnconfigure(0, weight=1)
        self.settings_command_center.grid_columnconfigure(1, weight=1)

        query_frame = ctk.CTkFrame(self.settings_command_center)
        query_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 8))
        for i in range(4):
            query_frame.grid_columnconfigure(i, weight=1)

        ctk.CTkLabel(query_frame, text="Scan Query").grid(row=0, column=0, sticky="w", padx=4, pady=(6, 2))
        self.command_scan_query_entry = ctk.CTkEntry(query_frame, placeholder_text="koboldcpp, gguf, speech to text python...")
        self.command_scan_query_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(query_frame, text="Target Repository").grid(row=0, column=2, sticky="w", padx=4, pady=(6, 2))
        self.command_repo_target_entry = ctk.CTkEntry(query_frame, placeholder_text="LostRuins/koboldcpp")
        self.command_repo_target_entry.grid(row=1, column=2, columnspan=2, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(query_frame, text="Target Core").grid(row=2, column=0, sticky="w", padx=4, pady=(6, 2))
        self.command_core_target_entry = ctk.CTkEntry(query_frame, placeholder_text="Scientist")
        self.command_core_target_entry.grid(row=3, column=0, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(query_frame, text="Plugin").grid(row=2, column=1, sticky="w", padx=4, pady=(6, 2))
        self.command_plugin_target_entry = ctk.CTkEntry(query_frame, placeholder_text="repo_scout")
        self.command_plugin_target_entry.grid(row=3, column=1, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(query_frame, text="Watch Source").grid(row=2, column=2, sticky="w", padx=4, pady=(6, 2))
        self.command_watch_source = ctk.CTkOptionMenu(query_frame, values=["github", "huggingface"])
        self.command_watch_source.grid(row=3, column=2, sticky="ew", padx=4, pady=(0, 6))

        ctk.CTkLabel(query_frame, text="Memory Term").grid(row=2, column=3, sticky="w", padx=4, pady=(6, 2))
        self.command_memory_term_entry = ctk.CTkEntry(query_frame, placeholder_text="koboldcpp")
        self.command_memory_term_entry.grid(row=3, column=3, sticky="ew", padx=4, pady=(0, 6))

        toggle_frame = ctk.CTkFrame(self.settings_command_center)
        toggle_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 8))
        for i in range(4):
            toggle_frame.grid_columnconfigure(i, weight=1)

        self.auto_learning_toggle_var = ctk.BooleanVar(value=False)
        self.auto_ingest_toggle_var = ctk.BooleanVar(value=False)
        self.kobold_toggle_var = ctk.BooleanVar(value=False)
        self.kobold_thoughts_toggle_var = ctk.BooleanVar(value=False)

        self.auto_learning_switch = ctk.CTkSwitch(toggle_frame, text="Autonomous Learning", variable=self.auto_learning_toggle_var, command=self._toggle_auto_learning_from_settings)
        self.auto_learning_switch.grid(row=0, column=0, sticky="w", padx=8, pady=8)

        self.auto_ingest_switch = ctk.CTkSwitch(toggle_frame, text="Auto Ingest Repos", variable=self.auto_ingest_toggle_var, command=self._toggle_auto_ingest_from_settings)
        self.auto_ingest_switch.grid(row=0, column=1, sticky="w", padx=8, pady=8)

        self.kobold_switch = ctk.CTkSwitch(toggle_frame, text="Kobold Routing", variable=self.kobold_toggle_var, command=self._toggle_kobold_from_settings)
        self.kobold_switch.grid(row=0, column=2, sticky="w", padx=8, pady=8)

        self.kobold_thoughts_switch = ctk.CTkSwitch(toggle_frame, text="Show Reasoning", variable=self.kobold_thoughts_toggle_var, command=self._toggle_kobold_thoughts_from_settings)
        self.kobold_thoughts_switch.grid(row=0, column=3, sticky="w", padx=8, pady=8)

        button_groups = [
            ("Repository + Dialogue", 2, 0, [
                ("Repo Status", lambda: self._run_settings_command("/repo status")),
                ("Repo Cores", lambda: self._run_settings_command("/repo cores")),
                ("Show Core", self._settings_show_core),
                ("Reload Repo", lambda: self._run_settings_command("/repo reload")),
                ("Connect Repo Path", self._settings_connect_repo),
                ("Dialogue Status", lambda: self._run_settings_command("/dialogue status")),
                ("Evolve Core", self._settings_evolve_core),
            ]),
            ("Scan + Assimilation", 2, 1, [
                ("Scan GitHub", lambda: self._run_settings_command(f"/scan github {self.command_scan_query_entry.get().strip()}")),
                ("Scan Hugging Face", lambda: self._run_settings_command(f"/scan huggingface {self.command_scan_query_entry.get().strip()}")),
                ("Scan All", lambda: self._run_settings_command(f"/scan all {self.command_scan_query_entry.get().strip()}")),
                ("List Indexed", lambda: self._run_settings_command("/repos list")),
                ("Show Repo", self._settings_show_repo),
                ("Learn Repo", self._settings_learn_repo),
                ("Ingest Repo", self._settings_ingest_repo),
                ("Ingest Top 3", lambda: self._run_settings_command("/repos ingest-top 3")),
                ("Imported Repos", lambda: self._run_settings_command("/repos imported")),
                ("Clear Index", lambda: self._run_settings_command("/repos clear")),
            ]),
            ("Automation + Memory", 3, 0, [
                ("Auto Status", lambda: self._run_settings_command("/auto status")),
                ("Auto Run Now", lambda: self._run_settings_command("/auto run")),
                ("Add Watch", self._settings_add_watch),
                ("Memory Status", lambda: self._run_settings_command("/memory status")),
                ("Memory Topics", lambda: self._run_settings_command("/memory topics")),
                ("Memory Facts", lambda: self._run_settings_command("/memory facts")),
                ("Show Memory Term", self._settings_show_memory_term),
            ]),
            ("Plugins + LLM", 3, 1, [
                ("Plugins List", lambda: self._run_settings_command("/plugins list")),
                ("Enable Plugin", self._settings_enable_plugin),
                ("Disable Plugin", self._settings_disable_plugin),
                ("Run Plugin", self._settings_run_plugin),
                ("Reload Plugins", lambda: self._run_settings_command("/plugins reload")),
                ("Kobold Status", lambda: self._run_settings_command("/kobold status")),
                ("Kobold Models", lambda: self._run_settings_command("/kobold models")),
                ("Apriel Preset", lambda: self._run_settings_command("/kobold profile apriel")),
            ]),
        ]

        for title_text, row, col, buttons in button_groups:
            frame = ctk.CTkFrame(self.settings_command_center)
            frame.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)
            frame.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(frame, text=title_text, font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 6))
            for idx, (label, command) in enumerate(buttons, start=1):
                ctk.CTkButton(frame, text=label, command=command).grid(row=idx, column=0, sticky="ew", padx=8, pady=3)

        help_frame = ctk.CTkFrame(self.settings_command_center)
        help_frame.grid(row=4, column=0, columnspan=2, sticky="ew", padx=4, pady=(4, 8))
        help_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(help_frame, text="Command Catalog", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.command_catalog_box = ctk.CTkTextbox(help_frame, height=120)
        self.command_catalog_box.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.command_catalog_box.insert("1.0",
            "/repo status | /repo cores | /repo core <Name> | /repo connect <path-or-url> | /repo reload\n"
            "/scan github <query> | /scan huggingface <query> | /scan all <query>\n"
            "/repos list | /repos show <name> | /repos learn <name> | /repos ingest <name> | /repos ingest-top [n] | /repos imported | /repos clear\n"
            "/auto status | /auto on | /auto off | /auto watch <source> <query> | /auto ingest on|off | /auto run\n"
            "/dialogue status | /dialogue evolve <Core>\n"
            "/memory status | /memory topics | /memory facts | /memory show <term>\n"
            "/plugins list | /plugins enable <name> | /plugins disable <name> | /plugins run <name> | /plugins reload\n"
            "/kobold status | /kobold models | /kobold on | /kobold off | /kobold profile apriel | /kobold thoughts on|off"
        )
        self.command_catalog_box.configure(state="disabled")

        output_frame = ctk.CTkFrame(self.settings_command_center)
        output_frame.grid(row=5, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 8))
        output_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(output_frame, text="Command Output", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self.command_output_box = ctk.CTkTextbox(output_frame, height=180)
        self.command_output_box.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        self.command_output_box.insert("1.0", "Ready. Use the buttons above to drive repo scanning, ingestion, automation, memory, plugins, and Kobold settings.")
        self.command_output_box.configure(state="disabled")


    def _intelligence_query_value(self, default_text: str = ""):
        value = ""
        try:
            value = (self.intel_query_entry.get() or "").strip()
        except Exception:
            value = ""
        if not value:
            try:
                value = (self.command_scan_query_entry.get() or "").strip()
            except Exception:
                value = ""
        return value or default_text

    def _intelligence_repo_value(self):
        value = ""
        try:
            value = (self.intel_repo_entry.get() or "").strip()
        except Exception:
            value = ""
        if not value:
            try:
                value = (self.command_repo_target_entry.get() or "").strip()
            except Exception:
                value = ""
        return value

    def _intelligence_core_value(self):
        value = ""
        try:
            value = (self.intel_core_entry.get() or "").strip()
        except Exception:
            value = ""
        if not value:
            try:
                value = (self.command_core_target_entry.get() or "").strip()
            except Exception:
                value = ""
        return value or "Scientist"

    def _run_intel_command(self, command_text: str):
        reply = self._run_settings_command(command_text)
        self._refresh_intelligence_dashboard()
        return reply

    def _intelligence_add_watch(self):
        source = "github"
        try:
            source = self.intel_watch_source.get()
        except Exception:
            pass
        query = self._intelligence_query_value("")
        if not query:
            self._set_command_output("Enter a scan query first.")
            return
        self._run_intel_command(f"/auto watch {source} {query}")

    def _intelligence_ingest_repo(self):
        repo_name = self._intelligence_repo_value()
        if not repo_name:
            self._set_command_output("Enter a target repository first.")
            return
        self._run_intel_command(f"/repos ingest {repo_name}")

    def _intelligence_evolve_core(self):
        self._run_intel_command(f"/dialogue evolve {self._intelligence_core_value()}")

    def _intelligence_brain_search(self):
        query = self._intelligence_query_value("")
        if not query:
            self._set_command_output("Enter a brain search query first.")
            return
        self._run_intel_command(f"/brain search {query}")

    def _intelligence_brain_related(self):
        target = self._intelligence_repo_value() or self._intelligence_query_value("")
        if not target:
            self._set_command_output("Enter a repository or concept first.")
            return
        self._run_intel_command(f"/brain related {target}")

    def _enable_intelligence_automation(self):
        try:
            reply = self.engine.enable_autonomous_learning()
        except Exception:
            reply = self._run_intel_command("/auto on")
        else:
            self._set_command_output(reply)
            self._refresh_now()
            self._refresh_intelligence_dashboard()
        return reply

    def _disable_intelligence_automation(self):
        try:
            reply = self.engine.disable_autonomous_learning()
        except Exception:
            reply = self._run_intel_command("/auto off")
        else:
            self._set_command_output(reply)
            self._refresh_now()
            self._refresh_intelligence_dashboard()
        return reply

    def _toggle_intelligence_automation(self):
        try:
            status = self.engine.get_autonomous_status()
            enabled = bool((status or {}).get("enabled", False))
        except Exception:
            enabled = False
        if enabled:
            return self._disable_intelligence_automation()
        return self._enable_intelligence_automation()

    def _refresh_intelligence_dashboard(self):
        payload = {}
        try:
            payload = self.engine.get_intelligence_dashboard()
        except Exception as exc:
            payload = {
                "cards": [{"label": "Dashboard Error", "value": "!", "detail": str(exc)}],
                "overview": str(exc),
                "watches": "",
                "recent_repositories": "",
                "recent_imported": "",
                "topics": "",
                "plugins": "",
                "facts": "",
            }

        cards = list(payload.get("cards", []) or [])
        for idx, triple in enumerate(getattr(self, "intel_card_labels", [])):
            title_lbl, value_lbl, detail_lbl = triple
            row = cards[idx] if idx < len(cards) else {}
            try:
                title_lbl.configure(text=row.get("label", "—"))
                value_lbl.configure(text=str(row.get("value", "—")))
                detail_lbl.configure(text=row.get("detail", ""))
            except Exception:
                pass

        if hasattr(self, "intel_overview_box"):
            self._set_textbox(self.intel_overview_box, payload.get("overview", ""), "intel_overview_box")
        if hasattr(self, "intel_watches_box"):
            self._set_textbox(self.intel_watches_box, payload.get("watches", ""), "intel_watches_box")
        if hasattr(self, "intel_recent_repo_box"):
            self._set_textbox(self.intel_recent_repo_box, payload.get("recent_repositories", ""), "intel_recent_repo_box")
        if hasattr(self, "intel_imported_box"):
            self._set_textbox(self.intel_imported_box, payload.get("recent_imported", ""), "intel_imported_box")
        if hasattr(self, "intel_topics_box"):
            self._set_textbox(self.intel_topics_box, payload.get("topics", ""), "intel_topics_box")
        auto = dict(payload.get("automation", {}) or {})
        if hasattr(self, "intel_auto_status_label"):
            try:
                state_text = "🟢 Autonomous Learning ACTIVE" if auto.get("enabled") else "🔴 Autonomous Learning OFF"
                self.intel_auto_status_label.configure(text=state_text)
            except Exception:
                pass
        if hasattr(self, "intel_auto_meta_label"):
            try:
                self.intel_auto_meta_label.configure(
                    text=f"Last run: {auto.get('last_run_text', 'Never')} • Next: {auto.get('next_run_text', 'disabled')} • Watches: {auto.get('watch_count', 0)}"
                )
            except Exception:
                pass
        if hasattr(self, "intel_auto_toggle_button"):
            try:
                self.intel_auto_toggle_button.configure(text="Disable Automation" if auto.get("enabled") else "Enable Automation")
            except Exception:
                pass

        if hasattr(self, "intel_plugins_box"):
            combined = payload.get("plugins", "")
            facts = payload.get("facts", "")
            if facts:
                combined = (combined + "\n\nRecent Facts\n" + facts).strip()
            self._set_textbox(self.intel_plugins_box, combined, "intel_plugins_box")


    def _build_log_tab(self):
        tab = self.tools.tab("Log")
        self.log_box = ctk.CTkTextbox(tab)
        self.log_box.pack(fill="both", expand=True, padx=8, pady=8)

    # ---------- helpers ----------

    def _open_page(self, page: str):
        try:
            self.tools.set(page)
        except Exception:
            return

    def _set_textbox(self, box: ctk.CTkTextbox, text: str, cache_key: str | None = None):
        cache_key = cache_key or str(box)
        new_text = text or ""
        if self._textbox_cache.get(cache_key) == new_text:
            return

        self.__dict__.setdefault("_textbox_update_times", {})
        now = time.time()
        try:
            page_name = self.tools.get()
        except Exception:
            page_name = ""

        # Reduce scroll-wheel twitch on constantly updating overview/world textboxes
        if cache_key in {"overview_box", "worldmap_info", "netmap_box"} and page_name in {"Overview", "WorldMap", "NetMap"}:
            last = float(self._textbox_update_times.get(cache_key, 0.0))
            if now - last < 0.85:
                self._textbox_cache[cache_key] = new_text
                return

        try:
            y0, y1 = box.yview()
        except Exception:
            y0, y1 = 0.0, 1.0

        at_bottom = y1 >= 0.995

        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("end", new_text)
        box.configure(state="disabled")

        try:
            if at_bottom:
                box.see("end")
            else:
                box.yview_moveto(y0)
        except Exception:
            pass

        self._textbox_cache[cache_key] = new_text
        self._textbox_update_times[cache_key] = now

    def _replace_listbox(self, key, listbox, rows):
        signature = tuple(rows)
        if self._list_signatures.get(key) == signature:
            return False

        try:
            y0 = listbox.yview()[0]
        except Exception:
            y0 = 0.0

        listbox.delete(0, "end")
        for row in rows:
            listbox.insert("end", row)

        try:
            listbox.yview_moveto(y0)
        except Exception:
            pass

        self._list_signatures[key] = signature
        return True

    def _append_chat_line(self, line: str):

        self.chat_history.configure(state="normal")
        self.chat_history.insert("end", line.rstrip() + "\n")
        self.chat_history.see("end")
        self.chat_history.configure(state="disabled")

    def _selected_index(self, listbox, key=None):
        sel = listbox.curselection()
        if sel:
            idx = int(sel[0])
            if key:
                self._selected_rows[key] = idx
            return idx
        if key:
            return self._selected_rows.get(key)
        return None

    def _restore_selection(self, key, listbox, size):
        if size <= 0:
            self._selected_rows.pop(key, None)
            return None
        idx = self._selected_rows.get(key)
        if idx is None:
            return None
        idx = max(0, min(int(idx), size - 1))
        self._selected_rows[key] = idx
        try:
            listbox.selection_clear(0, "end")
            listbox.selection_set(idx)
            listbox.activate(idx)
        except Exception:
            pass
        return idx

    def _set_command_output(self, text: str):
        box = getattr(self, "command_output_box", None)
        if box is None:
            return
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("end", (text or "").strip() or "Done.")
        box.see("end")
        box.configure(state="disabled")

    def _run_settings_command(self, command_text: str, *, echo: bool = True):
        command_text = (command_text or "").strip()
        if not command_text:
            self._set_command_output("Nothing to run.")
            return ""
        reply, handled = self.engine.send_chat(command_text)
        if echo:
            self._append_chat_line(f"> {command_text}")
            if reply:
                self._append_chat_line(reply)
        if self.autospeak_var.get() and reply:
            self._prepare_tts_for_current_core()
            self.tts.speak(reply)
        self._set_command_output(reply or f"Executed: {command_text}")
        self._refresh_now()
        return reply

    def _settings_repo_source_value(self):
        value = ""
        try:
            value = (self.dialogue_repo_source_entry.get() or "").strip()
        except Exception:
            value = ""
        return value

    def _settings_connect_repo(self):
        target = self._settings_repo_source_value() or (self.dialogue_repo_path_entry.get().strip() if hasattr(self, "dialogue_repo_path_entry") else "")
        if not target:
            self._set_command_output("Set Dialogue Repo Path or Dialogue Repo Source first.")
            return
        self._run_settings_command(f"/repo connect {target}")

    def _settings_show_core(self):
        core_name = (self.command_core_target_entry.get() or "").strip() if hasattr(self, "command_core_target_entry") else ""
        if not core_name:
            core_name = "Scientist"
        self._run_settings_command(f"/repo core {core_name}")

    def _settings_evolve_core(self):
        core_name = (self.command_core_target_entry.get() or "").strip() if hasattr(self, "command_core_target_entry") else ""
        if not core_name:
            core_name = "Scientist"
        self._run_settings_command(f"/dialogue evolve {core_name}")

    def _settings_show_repo(self):
        repo_name = (self.command_repo_target_entry.get() or "").strip() if hasattr(self, "command_repo_target_entry") else ""
        if not repo_name:
            self._set_command_output("Enter a target repository name first.")
            return
        self._run_settings_command(f"/repos show {repo_name}")

    def _settings_learn_repo(self):
        repo_name = (self.command_repo_target_entry.get() or "").strip() if hasattr(self, "command_repo_target_entry") else ""
        if not repo_name:
            self._set_command_output("Enter a target repository name first.")
            return
        self._run_settings_command(f"/repos learn {repo_name}")

    def _settings_ingest_repo(self):
        repo_name = (self.command_repo_target_entry.get() or "").strip() if hasattr(self, "command_repo_target_entry") else ""
        if not repo_name:
            self._set_command_output("Enter a target repository name first.")
            return
        self._run_settings_command(f"/repos ingest {repo_name}")

    def _settings_add_watch(self):
        query = (self.command_scan_query_entry.get() or "").strip() if hasattr(self, "command_scan_query_entry") else ""
        source = self.command_watch_source.get() if hasattr(self, "command_watch_source") else "github"
        if not query:
            self._set_command_output("Enter a scan query first.")
            return
        self._run_settings_command(f"/auto watch {source} {query}")

    def _settings_show_memory_term(self):
        term = (self.command_memory_term_entry.get() or "").strip() if hasattr(self, "command_memory_term_entry") else ""
        if not term:
            self._set_command_output("Enter a memory term first.")
            return
        self._run_settings_command(f"/memory show {term}")

    def _settings_enable_plugin(self):
        name = (self.command_plugin_target_entry.get() or "").strip() if hasattr(self, "command_plugin_target_entry") else ""
        if not name:
            self._set_command_output("Enter a plugin name first.")
            return
        self._run_settings_command(f"/plugins enable {name}")

    def _settings_disable_plugin(self):
        name = (self.command_plugin_target_entry.get() or "").strip() if hasattr(self, "command_plugin_target_entry") else ""
        if not name:
            self._set_command_output("Enter a plugin name first.")
            return
        self._run_settings_command(f"/plugins disable {name}")

    def _settings_run_plugin(self):
        name = (self.command_plugin_target_entry.get() or "").strip() if hasattr(self, "command_plugin_target_entry") else ""
        if not name:
            self._set_command_output("Enter a plugin name first.")
            return
        self._run_settings_command(f"/plugins run {name}")

    def _toggle_auto_learning_from_settings(self):
        enabled = bool(self.auto_learning_toggle_var.get())
        self._run_settings_command("/auto on" if enabled else "/auto off", echo=False)

    def _toggle_auto_ingest_from_settings(self):
        enabled = bool(self.auto_ingest_toggle_var.get())
        self._run_settings_command("/auto ingest on" if enabled else "/auto ingest off", echo=False)

    def _toggle_kobold_from_settings(self):
        enabled = bool(self.kobold_toggle_var.get())
        self._run_settings_command("/kobold on" if enabled else "/kobold off", echo=False)

    def _toggle_kobold_thoughts_from_settings(self):
        enabled = bool(self.kobold_thoughts_toggle_var.get())
        self._run_settings_command("/kobold thoughts on" if enabled else "/kobold thoughts off", echo=False)

    def _legacy_like_snapshot(self, snap):
        mood_label = ((snap.personality_state or {}).get("mood_label", "calm") if getattr(snap, "personality_state", None) else "calm")
        mood_map = {
            "calm": {"r": 0.25, "g": 0.9, "b": 1.0},
            "curious": {"r": 0.65, "g": 0.45, "b": 1.0},
            "focused": {"r": 1.0, "g": 0.75, "b": 0.25},
            "warm": {"r": 0.2, "g": 0.9, "b": 0.7},
            "alert": {"r": 1.0, "g": 0.5, "b": 0.2},
            "haunted": {"r": 0.45, "g": 0.5, "b": 1.0},
            "corrupted": {"r": 1.0, "g": 0.2, "b": 0.35},
        }
        bias = mood_map.get(mood_label, mood_map["calm"])
        glitch = min(1.0, float(getattr(snap, "corruption", 0.0)) / 100.0)
        if mood_label in {"corrupted", "haunted"}:
            glitch = max(glitch, 0.35)
        return {
            "global_bias": bias,
            "charge": float((snap.mood or {}).get("curiosity", 0.5)),
            "tension": float((snap.mood or {}).get("fear", 0.2)),
            "avg_corruption": glitch,
            "social": snap.social or {},
            "reflection": snap.reflection or snap.ui_hints.get("reflection", ""),
            "chat": snap.logs.get("chat", []),
            "intensity": float(snap.intensity),
        }

    def _current_reply(self):
        if not self.last_snapshot:
            return ""
        chat = (self.last_snapshot.logs or {}).get("chat", []) or []
        for msg in reversed(chat):
            if msg.get("role") != "user":
                return msg.get("text", "")
        return self.last_snapshot.reflection or ""


    def _seed_connector_fields(self):
        ok, payload = self.engine.load_connector_scaffold()
        if not ok or not isinstance(payload, dict):
            return
        widgets = {
            "discord_token_value": getattr(self, "discord_token_entry", None),
            "stream_url": getattr(self, "stream_url_entry", None),
            "github_org": getattr(self, "github_org_entry", None),
            "github_repo": getattr(self, "github_repo_entry", None),
            "bridge_host": getattr(self, "bridge_host_entry", None),
            "bridge_port": getattr(self, "bridge_port_entry", None),
            "openai_api_key": getattr(self, "openai_key_entry", None),
            "dialogue_repo_path": getattr(self, "dialogue_repo_path_entry", None),
            "dialogue_repo_source": getattr(self, "dialogue_repo_source_entry", None),
            "stt_model_path": getattr(self, "stt_model_path_entry", None),
            "tts_voice": getattr(self, "voice_name_entry", None),
            "tts_rate": getattr(self, "tts_rate_entry", None),
            "tts_volume": getattr(self, "tts_volume_entry", None),
        }
        for key, widget in widgets.items():
            if widget is None:
                continue
            try:
                widget.delete(0, "end")
                widget.insert(0, str(payload.get(key, "")))
            except Exception:
                pass
        try:
            self.browser_mode.set(payload.get("browser_ingest", "off") or "off")
            self.stt_mode.set(payload.get("stt_mode", "off") or "off")
            self.autospeak_var.set(bool(payload.get("tts_enabled", False)))
            self._toggle_tts()
        except Exception:
            pass
        self._apply_voice_connector_settings()
        try:
            llm_cfg = self.engine.connectors.state.get("llm", {})
            self.kobold_toggle_var.set(bool(llm_cfg.get("enabled", False)))
            self.kobold_thoughts_toggle_var.set(bool(llm_cfg.get("show_reasoning", False)))
        except Exception:
            pass
        try:
            self.auto_learning_toggle_var.set(bool(getattr(self.engine.autonomous_learning, "enabled", False)))
        except Exception:
            pass
        try:
            self.auto_ingest_toggle_var.set(bool(self.engine.dialogue_repository.config.get("auto_ingest_enabled", False)))
        except Exception:
            pass

    def _apply_voice_connector_settings(self):
        voice_cfg = (self.engine.connectors.state.get("voice", {}) if hasattr(self.engine, "connectors") else {}) or {}
        profile = {}
        try:
            profile = self.engine.get_current_voice_profile()
        except Exception:
            profile = {}
        self.tts.configure_for_profile(
            profile,
            preferred_voice=voice_cfg.get("tts_voice", ""),
            rate=voice_cfg.get("tts_rate", 185),
            volume=voice_cfg.get("tts_volume", 1.0),
        )
        self.tts.set_enabled(bool(self.autospeak_var.get()))
        self.stt.configure(
            model_path=voice_cfg.get("stt_model_path", ""),
            max_seconds=8,
        )
        try:
            self.tts_status.configure(text=self.tts.status_text())
            self.stt_status.configure(text=self.stt.status_text())
        except Exception:
            pass

    def _apply_voice_settings(self):
        payload = {
            "tts_enabled": bool(self.autospeak_var.get()),
            "tts_voice": self.voice_name_entry.get() if hasattr(self, "voice_name_entry") else "",
            "tts_rate": self.tts_rate_entry.get() if hasattr(self, "tts_rate_entry") else "185",
            "tts_volume": self.tts_volume_entry.get() if hasattr(self, "tts_volume_entry") else "1.0",
            "stt_model_path": self.stt_model_path_entry.get() if hasattr(self, "stt_model_path_entry") else "",
            "stt_mode": self.stt_mode.get() if hasattr(self, "stt_mode") else "off",
            "dialogue_repo_path": self.dialogue_repo_path_entry.get() if hasattr(self, "dialogue_repo_path_entry") else "",
            "dialogue_repo_source": self.dialogue_repo_source_entry.get() if hasattr(self, "dialogue_repo_source_entry") else "",
        }
        self.engine.save_connector_scaffold(payload)
        self._apply_voice_connector_settings()
        self._refresh_now()

    def _dictate_chat(self):
        try:
            self.stt_status.configure(text="Listening…")
        except Exception:
            pass
        self.stt.configure(model_path=self.stt_model_path_entry.get() if hasattr(self, "stt_model_path_entry") else "")
        self.stt.listen_async(self._on_stt_result)

    def _on_stt_result(self, text: str, error: str):
        def _apply():
            if error:
                self.stt_status.configure(text=error)
                return
            if text:
                self.chat_input.delete(0, "end")
                self.chat_input.insert(0, text)
                self.stt_status.configure(text=f"Heard: {text[:64]}")
            else:
                self.stt_status.configure(text="No speech recognized.")
        self.after(0, _apply)



    def _prepare_tts_for_current_core(self):
        voice_cfg = (self.engine.connectors.state.get("voice", {}) if hasattr(self.engine, "connectors") else {}) or {}
        profile = {}
        try:
            profile = self.engine.get_current_voice_profile()
        except Exception:
            profile = {}
        self.tts.configure_for_profile(
            profile,
            preferred_voice=voice_cfg.get("tts_voice", ""),
            rate=voice_cfg.get("tts_rate", 185),
            volume=voice_cfg.get("tts_volume", 1.0),
        )
        self.tts.set_enabled(bool(self.autospeak_var.get()))
        try:
            self.tts_status.configure(text=self.tts.status_text())
        except Exception:
            pass

    def _toggle_tts(self):
        self.tts.set_enabled(bool(self.autospeak_var.get()))
        self.tts_status.configure(text=self.tts.status_text())

    def _speak_last(self):
        reply = self._current_reply()
        if not reply:
            return
        self._prepare_tts_for_current_core()
        self.tts.set_enabled(True if self.tts.available else False)
        self.tts.speak(reply)
        try:
            self.companion.avatar.speak(reply)
        except Exception:
            pass
        try:
            self.desktop_companion.speak(reply)
        except Exception:
            pass
        self.tts_status.configure(text=self.tts.status_text())

    def _send_chat(self):
        text = (self.chat_input.get() or "").strip()
        if not text:
            return
        self.chat_input.delete(0, "end")
        reply, _ = self.engine.send_chat(text)
        if self.autospeak_var.get():
            self._prepare_tts_for_current_core()
            self.tts.speak(reply)
        try:
            self.companion.avatar.speak(reply)
        except Exception:
            pass
        try:
            self.desktop_companion.speak(reply)
        except Exception:
            pass
        self._refresh_now()

    def _feed_pet(self):
        self.engine.feed_pet()
        self._refresh_now()

    def _discover_pet(self):
        self.engine.discover_pet()
        self._refresh_now()

    def _upgrade_inventory(self):
        self.engine.upgrade_inventory()
        self._refresh_now()

    def _inventory_primary_action(self):
        if not self.last_snapshot:
            return
        idx = self._selected_index(self.inventory_list, "inventory")
        if idx is None:
            return
        item = (self._list_caches.get("inventory") or [None])[idx]
        if not item:
            return
        item_type = item.get("type")
        if item_type in {"gear", "relic", "cosmetic"}:
            self.engine.equip_item(idx)
        elif item_type in {"consumable", "core_shard"}:
            self.engine.use_item(idx)
        self._refresh_now()

    def _sell_inventory_item(self):
        if not self.last_snapshot:
            return
        idx = self._selected_index(self.inventory_list, "inventory")
        if idx is None:
            return
        item = (self._list_caches.get("inventory") or [None])[idx]
        if not item:
            return
        try:
            ok = self.engine.sell_item(idx)
        except Exception:
            ok = False
        if ok:
            self._append_chat_line("[SYSTEM] Inventory sale executed.")
            self._refresh_now()

    def _unequip_all(self):
        if not self.last_snapshot:
            return
        for slot, item in (self.last_snapshot.equipped or {}).items():
            if item:
                try:
                    self.engine.unequip_slot(slot)
                except Exception:
                    pass
        self._refresh_now()

    def _buy_shop_item(self):
        idx = self._selected_index(self.shop_list, "shop")
        if idx is None:
            return
        self.engine.buy_item(idx)
        self._refresh_now()

    def _reroll_shop(self):
        self.engine.reroll_shop()
        self._refresh_now()

    def _select_market_ticker(self):
        idx = self._selected_index(self.market_list, "market_cards")
        if idx is None:
            return
        cards = self._list_caches.get("market_cards") or []
        if idx >= len(cards):
            return
        ticker = cards[idx].get("ticker")
        if ticker:
            self.engine.set_selected_ticker(ticker)
        self._refresh_now()

    def _rotate_market(self):
        self.engine.rotate_market_watchlist()
        self._refresh_now()

    def _buy_market_ticker(self):
        idx = self._selected_index(self.market_list, "market_cards")
        cards = self._list_caches.get("market_cards") or []
        if idx is None or idx >= len(cards):
            return
        ticker = cards[idx].get("ticker")
        if ticker:
            self.engine.set_selected_ticker(ticker)
            self.engine.market_buy()
            self._refresh_now()

    def _sell_market_holding(self):
        idx = self._selected_index(self.holdings_list, "holdings")
        holdings = self._list_caches.get("holdings") or []
        if idx is None or idx >= len(holdings):
            return
        ticker = holdings[idx].get("ticker")
        if ticker:
            self.engine.set_selected_ticker(ticker)
            self.engine.market_sell()
            self._refresh_now()

    def _upgrade_skill(self):
        idx = self._selected_index(self.skill_list, "skills")
        if idx is None:
            return
        skills = self._list_caches.get("skills") or []
        if idx >= len(skills):
            return
        skill_id = skills[idx].get("id")
        if skill_id:
            self.engine.upgrade_skill(skill_id)
        self._refresh_now()

    def _set_active_core(self):
        idx = self._selected_index(self.core_list, "core_library")
        if idx is None:
            return
        cards = self._list_caches.get("core_library") or []
        if idx >= len(cards):
            return
        card = cards[idx]
        if not card.get("unlocked"):
            return
        raw = f"{card.get('core', '')}|{card.get('variant', 'female')}|{card.get('tier', card.get('rarity', 'Common'))}"
        self.engine.set_core_and_variant(raw)
        self._refresh_now()

    def _add_friend(self):
        code = (self.friend_code_entry.get() or "").strip()
        if not code:
            return
        self.engine.add_friend_code(code)
        self.friend_code_entry.delete(0, "end")
        self._refresh_now()

    def _export_packet(self):
        path = self.engine.export_social_packet()
        if path:
            messagebox.showinfo("Packet Exported", f"Social packet written to:\n{path}")

    def _import_packet(self):
        path = filedialog.askopenfilename(
            title="Import I.M.P-Node Packet",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        ok, message = self.engine.import_social_packet(path)
        title = "Packet Imported" if ok else "Packet Import Failed"
        if ok:
            messagebox.showinfo(title, message)
        else:
            messagebox.showerror(title, message)
        self._refresh_now()

    def _simulate_social_echo(self):
        self.engine.simulate_social_handshake()
        self._refresh_now()

    def _toggle_social_privacy(self, key: str):
        var = (getattr(self, "social_privacy_vars", {}) or {}).get(key)
        if var is None:
            return
        self.engine.set_social_privacy(key, bool(var.get()))
        self._refresh_now()

    def _archive_current_encounter(self):
        ok = False
        try:
            ok = bool(self.engine.archive_current_encounter())
        except Exception:
            ok = False
        title = "Encounter Archived" if ok else "Archive Failed"
        text = "The latest encounter was written into the codex archive." if ok else "No encounter was available to archive."
        try:
            if ok:
                messagebox.showinfo(title, text)
            else:
                messagebox.showwarning(title, text)
        except Exception:
            pass
        self._refresh_now()

    def _reload_assets(self):
        self.engine.reload_asset_manifest()
        self._refresh_now()

    def _save_slot_action(self):
        name = self.save_slot_entry.get().strip() if hasattr(self, "save_slot_entry") else "manual_slot"
        if not name:
            name = "manual_slot"
        ok = self.engine.manual_save_slot(name)
        msg = f"Manual save slot {'created' if ok else 'failed'}: {name}"
        self._set_textbox(self.settings_box, msg + "\n\nAvailable slots:\n" + "\n".join(s.get("name","") for s in self.engine.list_save_slots()), "settings_box")
        self._refresh_now()

    def _load_slot_action(self):
        name = self.save_slot_entry.get().strip() if hasattr(self, "save_slot_entry") else ""
        ok = self.engine.load_save_slot(name)
        msg = f"Load slot {'succeeded' if ok else 'failed'}: {name or '(blank)'}"
        self._set_textbox(self.settings_box, msg + "\n\nAvailable slots:\n" + "\n".join(s.get("name","") for s in self.engine.list_save_slots()), "settings_box")
        self._refresh_now()

    def _reset_save_action(self):
        ok = self.engine.reset_save_state()
        msg = "Current save reset." if ok else "Save reset failed."
        self._set_textbox(self.settings_box, msg + "\n\nAvailable slots:\n" + "\n".join(s.get("name","") for s in self.engine.list_save_slots()), "settings_box")
        self._refresh_now()

    def _refresh_save_slots(self):
        slots = []
        try:
            slots = self.engine.list_save_slots()
        except Exception:
            slots = []
        lines = ["Save Slots"]
        for row in slots:
            state = "ACTIVE" if row.get("active") else ("USED" if row.get("exists") else "EMPTY")
            lines.append(f"- Slot {row.get('slot')}: {state} • Level {row.get('level',1)} • Core {row.get('core','Scientist')}")
        self._set_textbox(self.settings_box, "\n".join(lines), "settings_box")

    def _load_selected_slot(self):
        slot = int(self.save_slot_menu.get())
        ok = self.engine.select_save_slot(slot)
        self._refresh_save_slots()
        if ok:
            self._refresh_now()

    def _save_current_slot(self):
        self.engine.save_current_slot()
        self._refresh_save_slots()

    def _reset_selected_slot(self):
        slot = int(self.save_slot_menu.get())
        self.engine.reset_selected_slot(slot)
        self._refresh_save_slots()

    def _save_connectors(self):
        payload = {
            "discord_token_value": self.discord_token_entry.get(),
            "stream_url": self.stream_url_entry.get(),
            "browser_ingest": self.browser_mode.get(),
            "stt_mode": self.stt_mode.get(),
            "github_org": self.github_org_entry.get(),
            "github_repo": self.github_repo_entry.get(),
            "bridge_host": self.bridge_host_entry.get(),
            "bridge_port": self.bridge_port_entry.get(),
            "openai_api_key": self.openai_key_entry.get(),
            "dialogue_repo_path": self.dialogue_repo_path_entry.get(),
            "dialogue_repo_source": self.dialogue_repo_source_entry.get(),
            "tts_enabled": bool(self.autospeak_var.get()),
            "tts_voice": self.voice_name_entry.get(),
            "tts_rate": self.tts_rate_entry.get(),
            "tts_volume": self.tts_volume_entry.get(),
            "stt_model_path": self.stt_model_path_entry.get(),
        }
        self.engine.save_connector_scaffold(payload)
        self._apply_voice_connector_settings()
        slots = self.engine.list_save_slots()
        lines = [
            "Connector scaffolds saved.",
            "Voice + repository settings updated.",
            "",
            "GitHub / Wiki commands",
            "- Use /repo status, /repo cores, /repo core <Name>, /repo connect <path>, or /repo reload.",
            "- Use /wiki <topic> for wiki-style lookup scaffolding.",
            "",
            "Save Slots",
        ] + [f"- {s.get('name','slot')}" for s in slots]
        self._set_textbox(self.settings_box, "\n".join(lines), "settings_box")
        self._refresh_now()

    def _simulate_connector(self, kind: str):
        self.engine.simulate_connector_event(kind)
        self._refresh_now()

    def _refresh_now(self):
        snap = self.engine.get_latest_snapshot()
        if snap is not None:
            self._render_snapshot(snap)

    def _set_active_pet(self):
        idx = self._selected_index(self.pet_list, "pets")
        if idx is None:
            return
        self.engine.set_active_pet(idx)
        self._refresh_now()

    # ---------- selection handlers ----------

    def _on_inventory_select(self, _evt=None):
        idx = self._selected_index(self.inventory_list, "inventory")
        items = self._list_caches.get("inventory") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.inventory_detail, "Select an inventory slot.", "inventory_detail")
            return

        item = items[idx]
        equipped_lines = ["Equipped Loadout", ""]
        for slot, eq in ((self.last_snapshot.equipped or {}) if self.last_snapshot else {}).items():
            equipped_lines.append(f"- {slot}: {eq.get('name') if eq else 'Empty'}")

        if not item:
            self._set_textbox(
                self.inventory_detail,
                "\n".join([f"Inventory Slot {idx}", "", "Empty slot.", ""] + equipped_lines),
                "inventory_detail",
            )
            return

        compare_rows = list(getattr(self.last_snapshot, "inventory_compare", []) or []) if self.last_snapshot else []
        compare_payload = compare_rows[idx] if idx < len(compare_rows) else None

        detail = self._format_item(item, idx)
        action_lines = ["", "Action"]
        if item.get("type") in {"gear", "relic", "cosmetic"}:
            action_lines.append("- Press 'Use / Equip' to equip this item.")
        elif item.get("type") in {"consumable", "core_shard"}:
            action_lines.append("- Press 'Use / Equip' to use this item.")
        else:
            action_lines.append("- No direct action is currently defined for this item.")
        action_lines.append("- Press 'Sell Selected' to liquidate this item.")
        compare_block = self._format_item_compare(compare_payload, item)
        sell_block = self._format_sell_preview(item)
        detail += "\n" + "\n".join(action_lines) + "\n\n" + compare_block + "\n\n" + sell_block + "\n\n" + "\n".join(equipped_lines)
        self._set_textbox(self.inventory_detail, detail, "inventory_detail")

    
    def _on_shop_select(self, _evt=None):
        idx = self._selected_index(self.shop_list, "shop")
        items = self._list_caches.get("shop") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.shop_detail, "Select a shop item.")
            return
        item = items[idx]
        compare_rows = list(getattr(self.last_snapshot, "shop_compare", []) or []) if self.last_snapshot else []
        compare_payload = compare_rows[idx] if idx < len(compare_rows) else None
        detail = self._format_item(item, idx, include_cost=True)
        detail += "\n\n" + self._format_shop_purchase_preview(item, compare_payload)
        self._set_textbox(self.shop_detail, detail)

    
    def _on_market_select(self, _evt=None):
        idx = self._selected_index(self.market_list, "market_cards")
        items = self._list_caches.get("market_cards") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.market_detail, "Select a ticker.")
            return
        card = items[idx]
        text = [
            f"{card.get('ticker', '?')} // {card.get('name', 'Corporation')}",
            "",
            f"Sector: {card.get('sector', 'Unknown')}",
            f"Price: ${card.get('price', 0)}",
            f"Change: {card.get('pct', 0)}%",
            f"Held: {card.get('held', 0)}",
            f"Summary: {card.get('summary', card.get('headline', 'No data'))}",
        ]
        self._set_textbox(self.market_detail, "\n".join(text))

    def _on_holding_select(self, _evt=None):
        idx = self._selected_index(self.holdings_list, "holdings")
        items = self._list_caches.get("holdings") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.holdings_detail, "Select a holding.")
            return
        item = items[idx]
        text = [
            f"{item.get('ticker', '?')} // {item.get('name', 'Holding')}",
            "",
            f"Sector: {item.get('sector', 'Unknown')}",
            f"Shares: {item.get('shares', 0)}",
            f"Value: ${item.get('value', 0)}",
            f"Portfolio Weight: {item.get('pct', 0)}%",
            "",
            "Use 'Sell Selected Holding' to liquidate one share from this position.",
        ]
        self._set_textbox(self.holdings_detail, "\n".join(text))

    def _mutation_catalog(self):
        return [
            {"id": "signal_halo", "title": "Signal Halo", "trigger": "Level 8+", "effect": "crown arc / shell halo", "desc": "A clean signal ring forms above the CRT shell."},
            {"id": "speaker_grin", "title": "Speaker Grin", "trigger": "Level 12+ or high bond", "effect": "speaker-mouth emphasis", "desc": "The shell grin becomes more expressive and speaker-like."},
            {"id": "crt_bloom", "title": "CRT Bloom", "trigger": "Level 16+ or trust growth", "effect": "soft tube bloom", "desc": "The display gains a richer analog glow."},
            {"id": "scan_scars", "title": "Scan Scars", "trigger": "Corruption 20+", "effect": "light horizontal scars", "desc": "Minor scan damage becomes visible across the shell."},
            {"id": "static_horns", "title": "Static Horns", "trigger": "Corruption 35+", "effect": "angled shell spikes", "desc": "Static gathers into horn-like signal protrusions."},
            {"id": "fractured_screen", "title": "Fractured Screen", "trigger": "Corruption 55+", "effect": "crack line", "desc": "The shell develops a visible fracture pattern."},
            {"id": "ghost_echo", "title": "Ghost Echo", "trigger": "Corruption 72+", "effect": "afterimage echo", "desc": "An echo of the face trails behind strong corrupted states."},
        ]

    def _core_meta(self, core_name: str):
        genders = {
            "Guardian": "Male", "Archivist": "Female", "Parasite": "Male", "Oracle": "Female",
            "Revenant": "Male", "Jester": "Male", "Sage": "Male", "Muse": "Female",
            "Rebel": "Male", "Companion": "Female", "Tactician": "Male", "Siren": "Female",
            "Scientist": "Female", "Merchant": "Male", "Engineer": "Male", "Watcher": "Female", "Dreamer": "Female",
        }
        return {"gender": genders.get(core_name, "Unknown")}

    def _pet_card_palette(self, mood: str):
        palette = {
            "curious": {"accent": "#8b73ff", "bar": "violet"},
            "playful": {"accent": "#ff9d4d", "bar": "amber"},
            "sleepy": {"accent": "#6f82ff", "bar": "indigo"},
            "alert": {"accent": "#ff6b7d", "bar": "red"},
            "loyal": {"accent": "#44d6a0", "bar": "teal"},
            "hungry": {"accent": "#f4c542", "bar": "gold"},
        }
        return palette.get((mood or "curious").lower(), {"accent": "#8b73ff", "bar": "violet"})

    def _pet_visual(self, pet_name: str):
        visuals = {
            "ByteMoth": {"glyph": "((/\\))", "motion": "flutter"},
            "Packet Pup": {"glyph": r"/\\_/\\", "motion": "bounce"},
            "Glitch Finch": {"glyph": "<:v:>", "motion": "skitter"},
            "Wormling": {"glyph": "~~o~~", "motion": "slither"},
            "Lantern Slug": {"glyph": "__@__", "motion": "glow-crawl"},
            "Halo Koi": {"glyph": "<°)))><", "motion": "drift"},
            "Virus Sprite": {"glyph": "{*}", "motion": "flicker-hop"},
        }
        return visuals.get(pet_name, {"glyph": "(o)", "motion": "idle"})

    def _set_active_familiar(self):
        idx = self._selected_index(self.pet_list, "pets")
        items = self._list_caches.get("pets") or []
        if idx is None or idx >= len(items):
            return
        pet = items[idx]
        name = pet.get("name")
        if not name:
            return
        try:
            ok = self.engine.pet.set_active_pet(name)
        except Exception:
            ok = False
        if ok:
            try:
                self.engine._save_state()
            except Exception:
                pass
            self._refresh_now()

    def _on_pet_select(self, _evt=None):
        idx = self._selected_index(self.pet_list, "pets")
        items = self._list_caches.get("pets") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.pet_detail, "Select a familiar to inspect or activate.", "pet_detail")
            return
        pet = items[idx]
        visual = self._pet_visual(pet.get("name", ""))
        active_pet = ((self.last_snapshot.pet or {}).get("active_pet", (self.last_snapshot.pet or {}).get("name", "")) if self.last_snapshot else "")
        is_active = "YES" if pet.get("name") == active_pet else "NO"
        palette = self._pet_card_palette(pet.get("mood", "curious"))
        glyph = visual.get("glyph", "(o)")
        card_lines = [
            f"{pet.get('name', 'Unknown Familiar')}",
            "",
            f"      {glyph}",
            "",
            f"Rarity: {pet.get('rarity', '?')}",
            f"Mood: {pet.get('mood', 'curious')}",
            f"Motion: {visual.get('motion', 'idle')}",
            f"Accent: {palette.get('accent', '#8b73ff')}",
            f"Hunger: {pet.get('hunger', '-')}",
            f"Energy: {pet.get('energy', '-')}",
            f"Bond: {int(float(pet.get('bond', 0)) * 100)}%",
            f"Favorite Item Type: {pet.get('favorite_item_type', 'unknown')}",
            f"Active: {is_active}",
        ]
        self._set_textbox(self.pet_card, "\n".join(card_lines), "pet_card")

        lines = [
            pet.get("name", "Unknown Familiar"),
            "",
            f"Sprite: {glyph}",
            f"Motion: {visual.get('motion', 'idle')}",
            f"Rarity: {pet.get('rarity', '?')}",
            f"Mood: {pet.get('mood', 'curious')}",
            f"Origin: {pet.get('origin', 'Unknown')}",
            f"Active: {is_active}",
            f"Bond: {int(float(pet.get('bond', 0)) * 100)}%",
            f"Buffs: {pet.get('buffs', {})}",
            f"Hunger: {pet.get('hunger', '-')}",
            f"Energy: {pet.get('energy', '-')}",
            f"Curiosity: {pet.get('curiosity', '-')}",
            f"Favorite Item Type: {pet.get('favorite_item_type', 'unknown')}",
            f"Last Reaction: {pet.get('last_reaction', '')}",
            "",
            "Use 'Set Active Familiar' to make this creature your current companion.",
        ]
        self._set_textbox(self.pet_detail, "\n".join(lines), "pet_detail")

    def _on_skill_select(self, _evt=None):
        idx = self._selected_index(self.skill_list, "skills")
        items = self._list_caches.get("skills") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.skill_detail, "Select a skill.")
            return
        skill = items[idx]
        next_cost = min(5, 1 + int(skill.get("level", 0)))
        can_upgrade = "Yes" if int(skill.get("level", 0)) < int(skill.get("max_level", 5)) else "Maxed"
        points_available = getattr(self.last_snapshot, "skill_points", 0) if self.last_snapshot else 0
        text = [
            f"{skill.get('name', 'Skill')}",
            "",
            skill.get("description", ""),
            "",
            f"Affinity: {skill.get('affinity', '')}",
            f"Level: {skill.get('level', 0)}/{skill.get('max_level', 5)}",
            f"Next Upgrade Cost: {next_cost} skill point(s)",
            f"Points Available: {points_available}",
            f"Upgradeable: {can_upgrade}",
        ]
        self._set_textbox(self.skill_detail, "\n".join(text), "skill_detail")

    def _on_perk_select(self, _evt=None):
        idx = self._selected_index(self.perk_list, "perks")
        items = self._list_caches.get("perks") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.perk_detail, "Select a perk or corruption event.", "perk_detail")
            return
        item = items[idx]
        if item.get("_entry_type") == "event":
            effect = item.get("effect", {}) or {}
            lines = [
                f"{item.get('title', 'Corruption Event')}",
                "",
                f"Severity: {str(item.get('severity', 'minor')).title()}",
                item.get("body", ""),
                "",
                f"Corruption: +{effect.get('corruption', 0)}",
                f"Credits: {effect.get('credits', 0)}",
                f"XP: {effect.get('xp', 0)}",
                f"Trace Gain: {effect.get('trace', 0)}",
                "",
                "Use 'Resolve Selected Event' to contain it.",
            ]
            self._set_textbox(self.perk_detail, "\n".join(lines), "perk_detail")
            return
        reasons = item.get("blocked_reasons", []) or []
        trait = item.get("trait", {}) or {}
        effects = item.get("effects", []) or []
        effect_lines = [f"- {e.get('type','effect')}: {e.get('kind', e.get('stat', ''))} {e.get('value', 0)}" for e in effects] or ["- No effects"]
        lines = [
            f"{item.get('name', 'Perk')}",
            "",
            f"Category: {item.get('category', '')}",
            f"Cost: {item.get('current_cost', item.get('cost', 1))} skill point(s)",
            f"Unlocked: {'Yes' if item.get('unlocked') else 'No'}",
            f"Ready: {'Yes' if item.get('ready') else 'No'}",
            "",
            item.get("description", ""),
            "",
            f"Trait Unlock: {trait.get('name', 'None')}",
            trait.get("description", ""),
            "",
            "Effects",
        ] + effect_lines
        if reasons:
            lines.extend(["", "Blocked By"] + [f"- {r}" for r in reasons])
        self._set_textbox(self.perk_detail, "\n".join(lines), "perk_detail")

    def _unlock_selected_perk(self):
        idx = self._selected_index(self.perk_list, "perks")
        items = self._list_caches.get("perks") or []
        if idx is None or idx >= len(items):
            return
        item = items[idx]
        if item.get("_entry_type") == "event":
            return
        perk_id = item.get("id")
        if perk_id:
            self.engine.unlock_perk(perk_id)
        self._refresh_now()

    def _resolve_selected_event(self):
        idx = self._selected_index(self.perk_list, "perks")
        items = self._list_caches.get("perks") or []
        if idx is None or idx >= len(items):
            return
        item = items[idx]
        if item.get("_entry_type") != "event":
            return
        event_uid = item.get("event_uid")
        if event_uid:
            self.engine.resolve_corruption_event(event_uid)
        self._refresh_now()

    def _on_core_select(self, _evt=None):
        idx = self._selected_index(self.core_list, "core_library")
        items = self._list_caches.get("core_library") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.core_detail, "Select a core.", "core_detail")
            return
        card = items[idx]
        active_name = ((getattr(self.last_snapshot, "personality_state", {}) or {}).get("display_name", "")) if self.last_snapshot else ""
        active_variant = getattr(self.last_snapshot, "active_variant", None) if self.last_snapshot else None
        active_tier = getattr(self.last_snapshot, "active_tier", None) if self.last_snapshot else None
        active = "YES" if (
            card.get("display_name") == active_name
            and card.get("variant") == active_variant
            and card.get("tier", card.get("rarity")) == active_tier
        ) else "NO"
        bonuses = card.get("stat_bonus", {}) or {}
        abilities = card.get("abilities", []) or []
        text = [
            f"{card.get('display_name', card.get('core', '?'))}",
            "",
            f"Core: {card.get('core', '?')}",
            f"Gender: {str(card.get('variant', '?')).title()}",
            f"Tier: {card.get('tier', card.get('rarity', '?'))}",
            f"Rarity: {card.get('rarity', '?')}",
            f"Active: {active}",
            f"Unlocked: {card.get('unlocked', False)}",
            f"Tagline: {card.get('tagline', '')}",
            "",
            card.get("summary", ""),
            "",
            "Stat Bonuses",
            f"- ATK {bonuses.get('attack',0)} • DEF {bonuses.get('defense',0)} • INS {bonuses.get('insight',0)} • CHA {bonuses.get('charm',0)} • STB {bonuses.get('stability',0)}",
            "",
            "Abilities",
        ] + [f"- {a}" for a in abilities[:6]]
        self._set_textbox(self.core_detail, "\n".join(text), "core_detail")

    def _on_social_select(self, _evt=None):
        idx = self._selected_index(self.social_list, "friends")
        items = self._list_caches.get("friends") or []
        if idx is None or idx >= len(items):
            social = (getattr(self.last_snapshot, "social", {}) if self.last_snapshot else {}) or {}
            summary = dict(social.get("sync_summary", {}) or {})
            privacy = dict(social.get("privacy", {}) or {})
            packet_log = list(social.get("packet_log", []) or [])
            text = [
                "Hive Network",
                "",
                f"Your Code: {social.get('friend_code', 'IMP-UNKNOWN')}",
                f"Linked Nodes: {summary.get('friend_count', len(items))}",
                f"Shared Modes: {', '.join(summary.get('shared_modes', [])) or 'none'}",
                "",
                "Privacy",
            ]
            for key, label in [
                ("share_core", "Share Core"),
                ("share_pet", "Share Familiar"),
                ("share_stats", "Share Stats"),
                ("allow_mood_sync", "Allow Mood Sync"),
            ]:
                text.append(f"- {label}: {'On' if privacy.get(key) else 'Off'}")
            if packet_log:
                text.extend(["", "Recent Packet Activity"])
                for entry in packet_log[-5:]:
                    text.append(f"- {entry.get('kind','packet').title()}: {entry.get('detail','')}")
            self._set_textbox(self.social_detail, "\n".join(text), "social_detail")
            return
        friend = items[idx]
        perms = dict(friend.get("permissions", {}) or {})
        text = [
            f"{friend.get('name', 'Unknown')}",
            "",
            f"Code: {friend.get('friend_code', friend.get('code', '?'))}",
            f"Link Strength: {friend.get('link_strength', '?')}",
            f"Status: {friend.get('status', '?')}",
            f"Core: {friend.get('core', '?')}",
            f"Variant: {friend.get('variant', '?')}",
            f"Bond: {friend.get('bond', '?')}",
            f"Mood: {friend.get('mood', '?')}",
        ]
        if friend.get("pet_name"):
            text.append(f"Familiar: {friend.get('pet_name')} ({friend.get('pet_mood', 'unknown')})")
        if friend.get("level") is not None:
            text.append(f"Level: {friend.get('level', '?')} / XP {friend.get('xp', 0)}")
        text.extend([
            "",
            "Permissions",
            f"- Shared Core: {'Yes' if perms.get('shared_core') else 'No'}",
            f"- Shared Familiar: {'Yes' if perms.get('shared_pet') else 'No'}",
            f"- Shared Stats: {'Yes' if perms.get('shared_stats') else 'No'}",
            "",
            friend.get("notes", "No notes."),
        ])
        self._set_textbox(self.social_detail, "\n".join(text), "social_detail")

    def _on_lore_select(self, _evt=None):
        idx = self._selected_index(self.lore_list, "lore")
        items = self._list_caches.get("lore") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.lore_detail, "Select a lore entry.", "lore_detail")
            return
        entry = items[idx]
        body = entry.get("body", entry.get("text", entry.get("description", "")))
        stamp = entry.get("timestamp")
        stamp_line = f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(stamp))}" if stamp else ""
        parts = [entry.get("title", "Entry"), "", f"Category: {entry.get('category', '')}"]
        if entry.get("source"):
            parts.append(f"Source: {entry.get('source')}")
        meta = entry.get("metadata") or {}
        if meta:
            for key in ("severity", "phase", "kind", "server_code", "zone"):
                if meta.get(key):
                    parts.append(f"{key.replace('_', ' ').title()}: {meta.get(key)}")
        if stamp_line:
            parts.extend([stamp_line])
        parts.extend(["", body])
        self._set_textbox(self.lore_detail, "\n".join(parts), "lore_detail")

    def _on_asset_select(self, _evt=None):
        idx = self._selected_index(self.asset_list, "assets")
        items = self._list_caches.get("assets") or []
        if idx is None or idx >= len(items):
            self._set_textbox(self.asset_detail, "Select an asset entry.", "asset_detail")
            return
        entry = items[idx]
        text = [
            f"{entry.get('group', '')} / {entry.get('category', '')}",
            "",
            f"Relative Path: {entry.get('path', '')}",
            f"Absolute Path: {entry.get('absolute_path', '')}",
            "",
            "Visual Control Zones",
            "- assets/<Core>/... drives core shell pieces and expressive assets.",
            "- ui_assets/<Category>/... drives menus, panels, and shell dressing.",
            "- Replace art here to push the neo-futuristic CRT direction harder.",
            "- Mood color, scanline glow, and glitch overlays stack on top of those base assets.",
            "",
            "Replace workflow",
            "1. Match the relative path in assets or ui_assets.",
            "2. Replace the file with your preferred visual.",
            "3. Reload the manifest.",
            "4. Refresh the view to see the shell update.",
        ]
        self._set_textbox(self.asset_detail, "\n".join(text), "asset_detail")

    def _render_snapshot(self, snap):
        self.last_snapshot = snap

        try:
            display_name = ((getattr(snap, 'personality_state', {}) or {}).get('display_name') or getattr(snap, 'core_id', 'Scientist'))
            tier = ((getattr(snap, 'personality_state', {}) or {}).get('tier') or getattr(snap, 'active_tier', 'Common'))
            mood = ((getattr(snap, 'personality_state', {}) or {}).get('mood_label', 'curious'))
            self.header_status.configure(text=f"Level {getattr(snap, 'level', 1)} • {display_name} • {tier} • {mood}")
        except Exception:
            pass

        try:
            sub = (getattr(snap, "ui_hints", {}) or {}).get("personality_summary", "") or ""
            if sub:
                self.header_sub.configure(text=sub)
        except Exception:
            pass

        try:
            current_reply = self._current_reply() or "Awaiting signal."
            dash_cards = (getattr(snap, "ui_hints", {}) or {}).get("dashboard_cards", [])
            self.companion.set_status(f"Mirror shell // {(getattr(snap, 'personality_state', {}) or {}).get('mood_label', 'calm')}")
            self.companion.update_avatar(self._legacy_like_snapshot(snap))
            self.desktop_companion.update_from_snapshot(snap, self._legacy_like_snapshot(snap), current_reply, dash_cards)
        except Exception:
            pass

        chat_items = ((getattr(snap, "logs", {}) or {}).get("chat", []) or [])
        chat_lines = []
        for msg in chat_items[-80:]:
            role = "YOU" if msg.get("role") == "user" else "IMP"
            chat_lines.append(f"{role}: {msg.get('text', '')}")
        chat_text = "\n".join(chat_lines) if chat_lines else "Boot sequence engaged."
        if self._last_chat_render != chat_text:
            self.chat_history.configure(state="normal")
            self.chat_history.delete("1.0", "end")
            self.chat_history.insert("end", chat_text)
            self.chat_history.see("end")
            self.chat_history.configure(state="disabled")
            self._last_chat_render = chat_text

        try:
            cards = (getattr(snap, "ui_hints", {}) or {}).get("dashboard_cards", []) or []
            self.quick_summary.configure(text=" • ".join(cards[:3]) if cards else "Status feed online.")
            self.current_page_label.configure(text=self.tools.get())
        except Exception:
            pass

        try:
            if time.time() - float(getattr(self, "_last_intel_refresh", 0.0)) > 1.2:
                self._refresh_intelligence_dashboard()
                self._last_intel_refresh = time.time()
        except Exception:
            pass

        overview_lines = [
            f"Core: {((getattr(snap, 'personality_state', {}) or {}).get('display_name', getattr(snap, 'core_id', '?')))}",
            f"Gender: {((getattr(snap, 'personality_state', {}) or {}).get('gender', getattr(snap, 'active_variant', '?')))}",
            f"Tier: {((getattr(snap, 'personality_state', {}) or {}).get('tier', getattr(snap, 'core_rarity', '?')))}",
            f"Level: {getattr(snap, 'level', 1)}",
            f"XP: {getattr(snap, 'xp', 0)}/{getattr(snap, 'xp_to_next', 100)}",
            f"Credits: {getattr(snap, 'credits', 0)}",
            f"Data Points: {getattr(snap, 'data_points', 0)}",
            f"Save Slot: {((getattr(snap, 'save_state', {}) or {}).get('current_slot', 1))}",
            "",
            "Dashboard",
        ]
        overview_lines.extend((getattr(snap, "ui_hints", {}) or {}).get("dashboard_cards", [])[:12])
        browser_ctx = ((getattr(snap, "activity", {}) or {}).get("excerpt") or (getattr(snap, "activity", {}) or {}).get("selection") or "")
        if browser_ctx:
            overview_lines.extend(["", "Browser Context", browser_ctx[:320]])
        rewards = ((getattr(snap, "logs", {}) or {}).get("chat", []) or [])
        reward_lines = [m.get("text","") for m in rewards[-8:] if "Mission complete:" in m.get("text","")]
        if reward_lines:
            overview_lines.extend(["", "Recent Reward Feed"] + reward_lines[-2:])
        overview_lines.extend(["", "Next Suggested Focus", "Deepen conversation, browser context, and world response loops."])
        self._set_textbox(self.overview_box, "\n".join(overview_lines), "overview_box")

        inv_items = list(getattr(snap, "inventory_slots", []) or [])
        self._list_caches["inventory"] = inv_items
        inventory_rows = []
        for idx, item in enumerate(inv_items):
            if item:
                qty = item.get("qty", item.get("count", 1))
                inventory_rows.append(f"{item.get('name', 'Unknown')} x{qty}")
            else:
                inventory_rows.append(f"[Empty Slot {idx+1}]")
        changed = self._replace_listbox("inventory", self.inventory_list, inventory_rows)
        if changed:
            self._restore_selection("inventory", self.inventory_list, len(inventory_rows))

        market = getattr(snap, "market", {}) or {}
        shop_items = list(getattr(snap, "shop_inventory", []) or [])
        self._list_caches["shop"] = shop_items
        shop_rows = [(f"{item.get('name', 'Unknown')} • ${item.get('cost', item.get('price', 0))}" if item else "[Empty Shop Slot]") for item in shop_items]
        changed = self._replace_listbox("shop", self.shop_list, shop_rows)
        if changed:
            sel = self._restore_selection("shop", self.shop_list, len(shop_rows))
            if sel is None and shop_rows:
                try:
                    self.shop_list.selection_set(0); self.shop_list.activate(0)
                except Exception:
                    pass
            if shop_items:
                self._on_shop_select()

        corp_cards = list(market.get("corp_cards", []) or [])
        self._list_caches["market_cards"] = corp_cards
        market_rows = [f"{c.get('ticker','?')} • ${c.get('price',0)} • {c.get('pct',0)}%" for c in corp_cards]
        changed = self._replace_listbox("market_cards", self.market_list, market_rows)
        if changed:
            sel = self._restore_selection("market_cards", self.market_list, len(market_rows))
            if sel is None and market_rows:
                try:
                    self.market_list.selection_set(0); self.market_list.activate(0)
                except Exception:
                    pass
            if corp_cards:
                self._on_market_select()

        holdings = list(market.get("holdings", []) or [])
        self._list_caches["holdings"] = holdings
        holding_rows = [f"{h.get('ticker','?')} • {h.get('shares',0)} shares • ${h.get('value',0)}" for h in holdings]
        changed = self._replace_listbox("holdings", self.holdings_list, holding_rows)
        if changed:
            sel = self._restore_selection("holdings", self.holdings_list, len(holding_rows))
            if sel is None and holding_rows:
                try:
                    self.holdings_list.selection_set(0); self.holdings_list.activate(0)
                except Exception:
                    pass
            if holdings:
                self._on_holding_select()
            else:
                self._set_textbox(self.holdings_detail, f"Cash: ${market.get('cash',0)}\nPnL: ${market.get('pnl',0)}", "holdings_detail")

        stats = getattr(snap, "stats", {}) or {}
        progress_lines = [
            f"Level: {getattr(snap, 'level', 1)}",
            f"XP: {getattr(snap, 'xp', 0)}/{getattr(snap, 'xp_to_next', 100)}",
            f"Skill Points: {getattr(snap, 'skill_points', 0)}",
            "",
            "Base Stats",
        ]
        for key in ["attack","defense","insight","charm","stability"]:
            if key in stats:
                progress_lines.append(f"- {key.title()}: {stats.get(key, 0)}")
        if "perk_summary" in stats:
            progress_lines.extend(["", "Perks", str(stats.get("perk_summary"))])
        progress_lines.extend(["", "NetMap",
            f"- Current Zone: {stats.get('current_zone', 'relay_gate')}",
            f"- Missions Started: {stats.get('missions_started', 0)}",
            f"- Missions Completed: {stats.get('missions_completed', 0)}",
            f"- Mutation Traces: {stats.get('mission_traces', 0)}",
            f"- Items Found: {stats.get('items_found', 0)}",
            f"- Knowledge Answers: {stats.get('knowledge_answers', 0)}",
        ])
        self._set_textbox(self.progress_box, "\n".join(progress_lines), "progress_box")

        skills = list(getattr(snap, "skills", []) or [])
        self._list_caches["skills"] = skills
        skill_rows = [f"{s.get('name','Skill')} • Lv {s.get('level',0)}/{s.get('max_level',5)}" for s in skills]
        changed = self._replace_listbox("skills", self.skill_list, skill_rows)
        if changed:
            sel = self._restore_selection("skills", self.skill_list, len(skill_rows))
            if sel is None and skill_rows:
                try:
                    self.skill_list.selection_set(0); self.skill_list.activate(0)
                except Exception:
                    pass
            if skills:
                self._on_skill_select()

        perk_rows = [dict(p) for p in (getattr(snap, "perks", []) or [])]
        event_rows = [{"_entry_type": "event", **dict(e)} for e in (getattr(snap, "corruption_events", []) or [])]
        self._list_caches["perks"] = perk_rows + event_rows
        perk_labels = []
        for p in self._list_caches["perks"]:
            if p.get("_entry_type") == "event":
                perk_labels.append(f"[EVENT] {p.get('title','Event')} • {str(p.get('severity','minor')).title()}")
            else:
                if p.get("unlocked"):
                    state = "UNLOCKED"
                elif p.get("can_unlock"):
                    state = "READY"
                elif p.get("ready"):
                    state = "LOW SP"
                else:
                    state = "LOCKED"
                perk_labels.append(f"{p.get('name','Perk')} • {p.get('category','')} • {state}")
        changed = self._replace_listbox("perks", self.perk_list, perk_labels)
        if changed:
            sel = self._restore_selection("perks", self.perk_list, len(perk_labels))
            if sel is None and perk_labels:
                try:
                    self.perk_list.selection_set(0); self.perk_list.activate(0)
                    self._selected_rows["perks"] = 0
                except Exception:
                    pass
        if self._list_caches["perks"]:
            self._on_perk_select()
        else:
            self._set_textbox(self.perk_card, "No perks or events loaded yet.", "perk_card")
            self._set_textbox(self.perk_detail, "No perks or events loaded yet.", "perk_detail")

        perk_summary_lines = []
        trait_rows = list(getattr(snap, "traits", []) or [])
        unlocked_count = len([p for p in perk_rows if p.get("unlocked")])
        perk_summary_lines.append(f"Unlocked Perks: {unlocked_count}/{len(perk_rows)}")
        perk_summary_lines.append(f"Skill Points Available: {getattr(snap, 'skill_points', 0)}")
        if trait_rows:
            perk_summary_lines.extend(["", "Traits"] + [f"- {t.get('name','Trait')}" for t in trait_rows[:5]])
        if event_rows:
            perk_summary_lines.extend(["", "Active Corruption Events"] + [f"- {e.get('title','Event')} ({str(e.get('severity','minor')).title()})" for e in event_rows[:4]])
        active_effects = list(getattr(snap, "active_effects", []) or [])
        if active_effects:
            perk_summary_lines.extend(["", "Active Effects"] + [f"- {e.get('perk_name','Perk')}: {e.get('type','effect')} {e.get('kind','')} {e.get('value',0)}" for e in active_effects[:5]])
        self._set_textbox(self.perk_card, "\n".join(perk_summary_lines) if perk_summary_lines else "No perk data loaded yet.", "perk_card")

        pet_payload = getattr(snap, "pet", {}) or {}
        pets = list(pet_payload.get("pets", []) or [])
        self._list_caches["pets"] = pets
        pet_rows = [f"{p.get('name','Familiar')} • {p.get('rarity','?')} • {p.get('mood','curious')}" for p in pets]
        changed = self._replace_listbox("pets", self.pet_list, pet_rows)
        if changed:
            sel = self._restore_selection("pets", self.pet_list, len(pet_rows))
            if sel is None and pet_rows:
                try:
                    self.pet_list.selection_set(0); self.pet_list.activate(0)
                    self._selected_rows["pets"] = 0
                except Exception:
                    pass
        if pets:
            self._on_pet_select()
        else:
            self._set_textbox(self.pet_card, "No familiar data loaded yet.", "pet_card")
            self._set_textbox(self.pet_detail, "No familiar data loaded yet.", "pet_detail")

        self._render_mutation_payload(snap)

        netmap = ((getattr(snap, "ui_hints", {}) or {}).get("netmap", {}) or {})
        if netmap:
            self._render_netmap_payload(netmap)
            self._render_worldmap_payload(netmap)

        core_library = list(getattr(snap, "core_library", []) or [])
        self._list_caches["core_library"] = core_library
        core_rows = []
        for card in core_library:
            marker = " [ACTIVE]" if card.get("active") else ""
            core_rows.append(f"{card.get('display_name', card.get('core','?'))} • {str(card.get('variant','?')).title()} • {card.get('tier', card.get('rarity','?'))}{marker}")
        changed = self._replace_listbox("core_library", self.core_list, core_rows)
        if changed:
            sel = self._restore_selection("core_library", self.core_list, len(core_rows))
            if sel is None and core_rows:
                active_idx = next((i for i,c in enumerate(core_library) if c.get("active")), 0)
                try:
                    self.core_list.selection_set(active_idx); self.core_list.activate(active_idx)
                    self._selected_rows["core_library"] = active_idx
                except Exception:
                    pass
            if core_library:
                self._on_core_select()

        social = getattr(snap, "social", {}) or {}
        friends = list(social.get("friends", []) or [])
        privacy = dict(social.get("privacy", {}) or {})
        if hasattr(self, "social_privacy_vars"):
            for key, var in self.social_privacy_vars.items():
                try:
                    if bool(var.get()) != bool(privacy.get(key, var.get())):
                        var.set(bool(privacy.get(key, var.get())))
                except Exception:
                    pass
        self._list_caches["friends"] = friends
        social_rows = [f"{f.get('name','Node')} • {f.get('code', f.get('friend_code','?'))} • {f.get('status','?')}" for f in friends]
        changed = self._replace_listbox("friends", self.social_list, social_rows)
        if changed:
            sel = self._restore_selection("friends", self.social_list, len(social_rows))
            if sel is None and social_rows:
                try:
                    self.social_list.selection_set(0); self.social_list.activate(0)
                except Exception:
                    pass
        if friends:
            self._on_social_select()
        else:
            self._set_textbox(self.social_detail, "No linked nodes yet. Add a friend code or import a packet.", "social_detail")

        lore_entries = list(getattr(snap, "lore_entries", []) or [])
        achievement_entries = [dict(a) | {"category": f"Achievement / {a.get('category', '')}", "body": a.get("desc", ""), "source": "achievement"} for a in (getattr(snap, "achievements", []) or []) if a.get("unlocked")]
        codex_state = getattr(snap, "codex_progress", {}) or {}
        codex_categories = list(getattr(snap, "codex_categories", []) or [])
        encounter_archive = list(getattr(snap, "encounter_archive", []) or [])
        if codex_state:
            lore_entries = [{
                "category": "Codex",
                "title": "Codex Summary",
                "body": f"Total entries: {codex_state.get('total', 0)}\nLore: {codex_state.get('lore_entries', 0)}\nPerk records: {codex_state.get('perk_entries', 0)}\nEvent records: {codex_state.get('event_entries', 0)}\nEncounter records: {codex_state.get('encounter_entries', 0)}\nRecovered records: {codex_state.get('recovered_entries', 0)}\nTraits: {codex_state.get('trait_entries', 0)}",
                "unlocked": True,
                "source": "codex",
            }] + codex_categories + lore_entries
        combined_lore = lore_entries + achievement_entries
        filter_value = self.lore_filter_menu.get() if hasattr(self, "lore_filter_menu") else "All"
        if filter_value and filter_value != "All":
            needle = filter_value.lower()
            filtered = []
            for entry in combined_lore:
                category = str(entry.get("category", "")).lower()
                title = str(entry.get("title", "")).lower()
                source = str(entry.get("source", "")).lower()
                if needle in category or needle in title or needle in source:
                    filtered.append(entry)
            combined_lore = filtered
        self._list_caches["lore"] = combined_lore
        lore_rows = [f"{e.get('category','')} • {e.get('title','Entry')}" for e in self._list_caches["lore"]]
        changed = self._replace_listbox("lore", self.lore_list, lore_rows)
        if changed:
            sel = self._restore_selection("lore", self.lore_list, len(lore_rows))
            if sel is None and lore_rows:
                try:
                    self.lore_list.selection_set(0); self.lore_list.activate(0)
                except Exception:
                    pass
        if lore_entries:
            self._on_lore_select()

        asset_summary = getattr(snap, "assets", {}) or {}
        asset_items = []
        manifest = dict(asset_summary.get("manifest", {}) or {})
        paths = dict(asset_summary.get("paths", {}) or {})
        for group_name, groups in manifest.items():
            base_dir = paths.get("core_assets" if group_name == "core_assets" else "ui_assets", "")
            for category, files in (groups or {}).items():
                for rel in files:
                    asset_items.append({
                        "group": group_name,
                        "category": category,
                        "path": rel,
                        "absolute_path": os.path.join(base_dir, rel) if base_dir else rel,
                        "display": f"{group_name} / {category} / {rel}",
                    })
        self._list_caches["assets"] = asset_items
        asset_rows = [a.get("display","asset") for a in asset_items]
        changed = self._replace_listbox("assets", self.asset_list, asset_rows)
        if changed:
            sel = self._restore_selection("assets", self.asset_list, len(asset_rows))
            if sel is None and asset_rows:
                try:
                    self.asset_list.selection_set(0); self.asset_list.activate(0)
                except Exception:
                    pass
        if asset_items:
            self._on_asset_select()

        if hasattr(self, "settings_box"):
            connector_lines = ["Connectors"]
            connectors = getattr(snap, "connectors", {}) or {}
            for name, payload in connectors.items():
                if isinstance(payload, dict):
                    connector_lines.append(f"- {name}: {payload.get('status', 'configured')}")
            save_state = getattr(snap, "save_state", {}) or {}
            connector_lines.extend(["", f"Save Path: {save_state.get('path','save_state.json')}", f"Autosave: {save_state.get('active', True)}", f"Current Slot: {save_state.get('current_slot', 1)}"])
            self._set_textbox(self.settings_box, "\n".join(connector_lines), "settings_box")

    def _rarity_tier(self, rarity: str) -> int:
        order = {"Common": 1, "Uncommon": 2, "Rare": 3, "Epic": 4, "Legendary": 5, "Mythic": 6}
        return order.get(rarity or "Common", 1)

    def _format_item_compare(self, compare_payload, fallback_item=None) -> str:
        item = fallback_item or {}
        if not item:
            return "Comparison\n- No item selected."
        if not compare_payload:
            if item.get("equipped_slot"):
                return f"Comparison\n- Slot: {item.get('equipped_slot')}\n- No equipped baseline detected."
            return "Comparison\n- This item does not occupy an equipment slot."
        lines = [
            "Comparison",
            f"- Slot: {compare_payload.get('slot') or 'N/A'}",
            f"- Candidate Score: {compare_payload.get('candidate_score', 0)}",
            f"- Equipped Score: {compare_payload.get('equipped_score', 0)}",
            f"- Verdict: {compare_payload.get('recommendation', 'Sidegrade')}",
        ]
        equipped_name = compare_payload.get("equipped_name")
        if equipped_name:
            lines.append(f"- Equipped: {equipped_name}")
        else:
            lines.append("- Equipped: Empty")
        delta = int(compare_payload.get("score_delta", 0) or 0)
        lines.append(f"- Score Delta: {delta:+d}")
        stat_delta = compare_payload.get("stat_delta") or {}
        if stat_delta:
            lines.extend(["", "Stat Delta"])
            for key, value in stat_delta.items():
                lines.append(f"- {key}: {int(value):+d}")
        return "\n".join(lines)

    def _format_sell_preview(self, item) -> str:
        if not item:
            return "Sell Preview\n- Empty slot."
        stack = int(item.get("stack", 1) or 1) if item.get("type") == "consumable" else 1
        base_value = int(item.get("value", max(1, int(item.get("cost", 0) or 0) // 2)) or 0)
        total = max(1, base_value * stack)
        lines = [
            "Sell Preview",
            f"- Base Value: {base_value}",
            f"- Quantity: {stack}",
            f"- Total Credits: {total}",
        ]
        if item.get("type") in {"gear", "relic", "cosmetic"}:
            lines.append("- Liquidation Rule: sells the full item.")
        elif item.get("type") == "consumable":
            lines.append("- Liquidation Rule: sells the full stack in one action.")
        else:
            lines.append("- Liquidation Rule: standard salvage payout.")
        cost = int(item.get("cost", 0) or 0)
        if cost:
            lines.append(f"- Recovery Rate: {round((total / max(1, cost * max(1, stack))) * 100)}% of shop cost basis")
        return "\n".join(lines)

    def _format_shop_purchase_preview(self, item, compare_payload=None) -> str:
        if not item:
            return "Purchase Preview\n- Empty shop slot."
        credits = int(getattr(self.last_snapshot, "credits", 0) or 0)
        cost = int(item.get("cost", 0) or 0)
        balance = credits - cost
        verdict = "Affordable" if balance >= 0 else "Insufficient credits"
        lines = [
            "Purchase Preview",
            f"- Cost: {cost}",
            f"- Current Credits: {credits}",
            f"- Post-Purchase Balance: {balance}",
            f"- Verdict: {verdict}",
        ]
        if compare_payload:
            lines.extend(["", self._format_item_compare(compare_payload, item)])
        return "\n".join(lines)

    def _format_item(self, item, idx: int, include_cost: bool = False) -> str:
        if not item:
            return f"Slot {idx}: Empty"
        lines = [
            f"{item.get('name', 'Unknown Item')}",
            "",
            f"Type: {item.get('type', '?')}",
            f"Rarity: {item.get('rarity', '?')}",
            f"Value: {item.get('value', 0)}",
        ]
        if item.get("stack"):
            lines.append(f"Count: {item.get('stack', 1)}")
        if include_cost:
            lines.append(f"Cost: {item.get('cost', 0)}")
        if item.get("equipped_slot"):
            lines.append(f"Equip Slot: {item.get('equipped_slot')}")
        rarity_order = {"Common":1,"Uncommon":2,"Rare":3,"Epic":4,"Legendary":5,"Mythic":6}
        lines.append(f"Rarity Tier: {rarity_order.get(item.get('rarity', 'Common'), 1)}")
        mods = item.get("stat_mods") or {}
        if mods:
            lines.append("")
            lines.append("Stat Mods")
            for k, v in mods.items():
                lines.append(f"- {k}: +{v}")
        provenance = item.get("provenance")
        flavor = item.get("flavor_text")
        desc = item.get("description")
        if desc:
            lines.extend(["", desc])
        if provenance:
            lines.extend(["", f"Provenance: {provenance}"])
        if flavor:
            lines.extend(["", f"Flavor: {flavor}"])
        effects = item.get("effects") or []
        if effects:
            lines.extend(["", "Effects"])
            for eff in effects:
                if eff.get("name"):
                    lines.append(f"- {eff.get('type', '?')} / {eff.get('name')}: {eff.get('amount', 0)}")
                else:
                    lines.append(f"- {eff.get('type', '?')}: {eff.get('amount', 0)}")
        perks = item.get("perks") or []
        if perks:
            lines.extend(["", "Perks"])
            for perk in perks:
                lines.append(f"- {perk.get('label', perk.get('id', 'perk'))}: {perk.get('desc', '')}")
        core_hint = item.get("core_hint")
        if core_hint:
            lines.extend(["", f"Core Affinity Hint: {core_hint}"])
        return "\n".join(lines)

    def poll(self):
        try:
            latest = None
            if hasattr(self.engine, "poll_snapshot"):
                latest = self.engine.poll_snapshot()
            if latest is None and hasattr(self.engine, "get_latest_snapshot"):
                latest = self.engine.get_latest_snapshot()
            if latest is not None:
                self._render_snapshot(latest)
        except Exception as exc:
            self._append_chat_line(f"[UI ERROR] {exc}")
        self.after(140, self.poll)

    def _on_close(self):
        try:
            self.tts.stop()
        except Exception:
            pass
        try:
            self.desktop_companion.close()
        except Exception:
            pass
        self.destroy()
