import tkinter as tk
import customtkinter as ctk


RARITY_COLORS = {
    "Common": "#6f7b8a",
    "Uncommon": "#3fbf7f",
    "Epic": "#ad6bff",
    "Legendary": "#ff9b3d",
    "Mythic": "#ff4d88",
}


def render_icon(canvas: tk.Canvas, seed: int, rarity: str = "Common"):
    import random
    rng = random.Random(seed)
    canvas.delete("all")
    color = RARITY_COLORS.get(rarity, "#6f7b8a")
    bg = "#111318"
    canvas.configure(bg=bg, highlightthickness=0)
    px = 6
    for x in range(8):
        for y in range(8):
            if rng.random() > 0.53 or (x in (3, 4) and y in (3, 4)):
                x1 = 4 + x * px
                y1 = 4 + y * px
                canvas.create_rectangle(x1, y1, x1 + px - 1, y1 + px - 1, fill=color, outline="")


class Tooltip:
    """Hover popups disabled for stability. Use docked inspectors instead."""

    @classmethod
    def hide_active(cls):
        return

    @classmethod
    def hide_all(cls):
        return

    def __init__(self, widget, text_getter):
        self.widget = widget
        self.text_getter = text_getter

    def show(self, _=None):
        return

    def schedule_hide(self, _=None):
        return

    def hide(self, _=None):
        return

class ItemTile(ctk.CTkFrame):
    def __init__(self, master, command=None, inspect_command=None):
        super().__init__(master, width=150, height=150, corner_radius=10)
        self.grid_propagate(False)
        self.command = command
        self.inspect_command = inspect_command
        self.item = None

        self.canvas = tk.Canvas(self, width=56, height=56, bg="#111318", highlightthickness=0)
        self.canvas.pack(pady=(10, 4))
        self.name_label = ctk.CTkLabel(self, text="Empty", wraplength=120, justify="center")
        self.name_label.pack(padx=6)
        self.meta_label = ctk.CTkLabel(self, text="", text_color="#9aa3b2")
        self.meta_label.pack()
        self.button = ctk.CTkButton(self, text="Select", width=110, command=self._action_clicked)
        self.button.pack(pady=(6, 8))
        self.bind("<Button-1>", lambda e: self._inspect_clicked())
        self.canvas.bind("<Button-1>", lambda e: self._inspect_clicked())
        self.name_label.bind("<Button-1>", lambda e: self._inspect_clicked())
        self.meta_label.bind("<Button-1>", lambda e: self._inspect_clicked())

    def _tooltip_text(self):
        item = self.item
        if not item:
            return ""
        stat_text = "\n".join(f"{k}: +{v}" for k, v in (item.get("stat_mods") or {}).items()) or "No stat mods"
        eff_text = ", ".join(e.get("type", "effect") for e in item.get("effects", [])) or "No special effects"
        return (
            f"{item.get('name','Item')}\n"
            f"Type: {item.get('type','?')}\n"
            f"Rarity: {item.get('rarity','?')}\n"
            f"Cost: {item.get('cost', item.get('value', 0))}\n\n"
            f"{item.get('description','No description')}\n\n"
            f"Stats\n{stat_text}\n\n"
            f"Effects: {eff_text}"
        )

    def _inspect_clicked(self):
        if self.inspect_command:
            self.inspect_command(self.get_item_data())

    def _action_clicked(self):
        if self.command:
            self.command()


    def get_item_data(self):
        return self.item if isinstance(self.item, dict) else None

    def set_item(self, item, action_text="Select"):
        self.item = item
        if not item:
            self.name_label.configure(text="Empty")
            self.meta_label.configure(text="")
            self.button.configure(text="—", state="disabled")
            self.canvas.delete("all")
            self.configure(border_width=0)
            return
        self.name_label.configure(text=item.get("name", "Item"))
        rarity = item.get("rarity", "Common")
        slot = item.get("equipped_slot", item.get("type", ""))
        self.meta_label.configure(text=f"{rarity} • {slot}")
        self.button.configure(text=action_text, state="normal")
        render_icon(self.canvas, int(item.get("icon_seed", 1)), rarity)
        self.configure(border_width=1, border_color=RARITY_COLORS.get(rarity, "#6f7b8a"))
