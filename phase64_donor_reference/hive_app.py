import os
import tkinter as tk
from tkinter import ttk, filedialog

class HiveApp(tk.Tk):
    def __init__(self, engine):
        super().__init__()
        self.engine = engine

        self.title("IMP Node Phase 64 – Local Fallback Engine")
        self.geometry("1180x860")

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.chat_tab = tk.Frame(notebook)
        self.avatar_tab = tk.Frame(notebook)
        self.character_tab = tk.Frame(notebook)

        notebook.add(self.chat_tab, text="Chat")
        notebook.add(self.avatar_tab, text="CRT Companion")
        notebook.add(self.character_tab, text="Character Card")

        self._build_chat_tab()
        self._build_avatar_tab()
        self._build_character_tab()
        self.refresh_avatar()
        self.refresh_character_summary()
        self.refresh_status()

    def _build_chat_tab(self):
        top = tk.Frame(self.chat_tab)
        top.pack(fill="x", padx=8, pady=8)

        url_row = tk.Frame(top)
        url_row.pack(fill="x")
        tk.Label(url_row, text="Chub/OpenAI-compatible endpoint").pack(side="left")
        self.url = tk.Entry(url_row, width=70)
        self.url.insert(0, "https://inference.chub.ai/v1/chat/completions")
        self.url.pack(side="left", padx=8)

        key_row = tk.Frame(top)
        key_row.pack(fill="x", pady=(6, 0))
        tk.Label(key_row, text="API key").pack(side="left")
        self.key = tk.Entry(key_row, width=48, show="*")
        self.key.pack(side="left", padx=8)
        tk.Button(key_row, text="Save Chub", command=self.save).pack(side="left")

        mode_row = tk.Frame(top)
        mode_row.pack(fill="x", pady=(8, 0))
        self.use_chub_var = tk.BooleanVar(value=False)
        self.fallback_var = tk.BooleanVar(value=True)
        tk.Checkbutton(mode_row, text="Use Chub API", variable=self.use_chub_var, command=self.toggle_use_chub).pack(side="left")
        tk.Checkbutton(mode_row, text="Fallback to Local Engine", variable=self.fallback_var, command=self.toggle_fallback).pack(side="left")

        char_row = tk.Frame(top)
        char_row.pack(fill="x", pady=(8, 0))
        tk.Label(char_row, text="Character").pack(side="left")
        self.char_var = tk.StringVar(value=self.engine.get_active_character())
        self.char_combo = ttk.Combobox(char_row, textvariable=self.char_var, values=self.engine.list_characters(), state="readonly", width=40)
        self.char_combo.pack(side="left", padx=8)
        tk.Button(char_row, text="Load Character", command=self.load_char).pack(side="left")

        self.input = tk.Entry(top, width=100)
        self.input.pack(fill="x", pady=(8, 0))
        tk.Button(top, text="Send", command=self.send).pack(anchor="w", pady=(6, 0))

        self.status_var = tk.StringVar(value="")
        tk.Label(top, textvariable=self.status_var).pack(anchor="w", pady=(6, 0))

        self.output = tk.Text(self.chat_tab, height=30, wrap="word")
        self.output.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_avatar_tab(self):
        self.avatar_canvas = tk.Canvas(self.avatar_tab, width=560, height=460, bg="#101414", highlightthickness=0)
        self.avatar_canvas.pack(padx=12, pady=12)

    def _build_character_tab(self):
        top = tk.Frame(self.character_tab)
        top.pack(fill="x", padx=8, pady=8)
        tk.Button(top, text="Refresh Summary", command=self.refresh_character_summary).pack(side="left")
        tk.Button(top, text="Export Card JSON", command=self.export_card).pack(side="left")
        tk.Button(top, text="Export Lorebook JSON", command=self.export_lorebook).pack(side="left")

        self.summary_text = tk.Text(self.character_tab, height=34, wrap="word")
        self.summary_text.pack(fill="both", expand=True, padx=8, pady=8)

    def refresh_status(self, extra=""):
        state = self.engine.get_runtime_status()
        base = f"Active character: {state['active_character']} | Use Chub: {state['use_chub']} | Local fallback: {state['fallback_to_local']}"
        if extra:
            base += f" | {extra}"
        self.status_var.set(base)

    def save(self):
        msg = self.engine.configure_chub(self.url.get(), self.key.get())
        self.refresh_status(msg)

    def toggle_use_chub(self):
        msg = self.engine.set_use_chub(self.use_chub_var.get())
        self.refresh_status(msg)

    def toggle_fallback(self):
        msg = self.engine.set_fallback_to_local(self.fallback_var.get())
        self.refresh_status(msg)

    def load_char(self):
        ok, msg = self.engine.set_character(self.char_var.get())
        self.refresh_status(msg)
        self.refresh_avatar()
        self.refresh_character_summary()

    def send(self):
        text = self.input.get().strip()
        ok, reply, source = self.engine.chat(text)
        self.output.insert("end", f"YOU: {text}\n")
        self.output.insert("end", f"AI: {reply}\n")
        self.output.insert("end", f"[{source}]\n\n")
        self.output.see("end")
        self.refresh_avatar()
        self.refresh_status(source)

    def refresh_avatar(self):
        payload = self.engine.get_avatar_payload()
        c = self.avatar_canvas
        c.delete("all")
        c.create_rectangle(80, 50, 480, 390, fill="#2a2f2f", outline="#5f7070", width=4)
        c.create_rectangle(110, 80, 450, 320, fill=payload["screen_color"], outline="#8fffd1", width=3)
        c.create_rectangle(235, 390, 325, 425, fill="#343d3d", outline="#5f7070", width=3)
        c.create_rectangle(195, 425, 365, 440, fill="#424b4b", outline="#5f7070", width=3)
        for y in range(86, 320, 8):
            c.create_line(110, y, 450, y, fill=payload["scanline"], width=1)

        eye = payload["face_color"]
        expr = payload["expression"]

        if expr == "talk":
            c.create_oval(175, 145, 225, 185, outline=eye, width=4)
            c.create_oval(315, 145, 365, 185, outline=eye, width=4)
            c.create_oval(235, 225, 305, 278, outline=eye, width=4)
        elif expr == "error":
            c.create_text(200, 165, text="X", fill=eye, font=("Consolas", 30, "bold"))
            c.create_text(340, 165, text="X", fill=eye, font=("Consolas", 30, "bold"))
            c.create_text(270, 242, text="ERR", fill=eye, font=("Consolas", 22, "bold"))
        elif expr == "flirty":
            c.create_line(175, 165, 225, 165, fill=eye, width=4)
            c.create_arc(320, 135, 370, 195, start=210, extent=120, style="arc", outline=eye, width=4)
            c.create_arc(210, 220, 330, 270, start=200, extent=140, style="arc", outline=eye, width=4)
        else:
            c.create_oval(175, 145, 225, 185, outline=eye, width=4)
            c.create_oval(315, 145, 365, 185, outline=eye, width=4)
            c.create_arc(205, 220, 335, 270, start=200, extent=140, style="arc", outline=eye, width=4)

        c.create_text(280, 34, text=payload["label"], fill="#baf9e1", font=("Consolas", 16, "bold"))
        c.create_text(280, 470-30, text=payload["subtitle"], fill="#baf9e1", font=("Consolas", 12))

    def refresh_character_summary(self):
        summary = self.engine.get_active_character_summary()
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("end", summary)

    def export_card(self):
        path = filedialog.asksaveasfilename(title="Export Character Card", initialfile=f"{self.engine.get_active_character()}_export.json", defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.engine.export_active_card())
        self.refresh_status(f"Exported card to {os.path.basename(path)}")

    def export_lorebook(self):
        path = filedialog.asksaveasfilename(title="Export Lorebook", initialfile=f"{self.engine.get_active_character()}_lorebook.json", defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.engine.export_active_lorebook())
        self.refresh_status(f"Exported lorebook to {os.path.basename(path)}")
