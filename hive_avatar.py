import math
import random
import time

class HiveAvatar:
    def __init__(self, canvas):
        self.canvas = canvas
        self.blink_timer = 0
        self.blink_state = 1.0
        self.last_blink = time.time()
        self.bubble = None
        self.bubble_text = ""
        self.bubble_start = 0
        self.bubble_duration = 0

    # --------------------------
    # Public update entry
    # --------------------------

    def update(self, snapshot):
        self.canvas.delete("avatar")

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        cx = w // 2
        cy = h // 2

        trust = snapshot["trust"]
        intensity = snapshot["intensity"]
        corruption = snapshot["bond"]  # subtle dim effect
        biases = snapshot["global_bias"]

        dominant = max(biases, key=biases.get)

        volatility = biases["Volatility"]

        # Jitter (only if volatile + low trust)
        jitter_strength = volatility * (1 - trust) * 10
        jx = random.uniform(-jitter_strength, jitter_strength)
        jy = random.uniform(-jitter_strength, jitter_strength)

        cx += jx
        cy += jy

        # Halo
        halo_radius = 80 + math.sin(time.time() * 2) * 5
        halo_color = self._get_bias_color(dominant)

        self.canvas.create_oval(
            cx - halo_radius,
            cy - halo_radius,
            cx + halo_radius,
            cy + halo_radius,
            outline=halo_color,
            width=3,
            tags="avatar"
        )

        # Head
        self.canvas.create_oval(
            cx - 60, cy - 60,
            cx + 60, cy + 60,
            fill="#1e1e1e",
            outline="white",
            tags="avatar"
        )

        self._update_blink(intensity)

        # Eye shape variation
        eye_curve = 1 - trust

        eye_width = 20
        eye_height = 15 * self.blink_state

        # Left Eye
        self.canvas.create_oval(
            cx - 30 - eye_width/2,
            cy - 10 - eye_height/2,
            cx - 30 + eye_width/2,
            cy - 10 + eye_height/2,
            fill="white",
            tags="avatar"
        )

        # Right Eye
        self.canvas.create_oval(
            cx + 30 - eye_width/2,
            cy - 10 - eye_height/2,
            cx + 30 + eye_width/2,
            cy - 10 + eye_height/2,
            fill="white",
            tags="avatar"
        )

        # Pupils
        pupil_size = 6 + intensity * 4

        self.canvas.create_oval(
            cx - 30 - pupil_size/2,
            cy - 10 - pupil_size/2,
            cx - 30 + pupil_size/2,
            cy - 10 + pupil_size/2,
            fill="black",
            tags="avatar"
        )

        self.canvas.create_oval(
            cx + 30 - pupil_size/2,
            cy - 10 - pupil_size/2,
            cx + 30 + pupil_size/2,
            cy - 10 + pupil_size/2,
            fill="black",
            tags="avatar"
        )

        # Mouth
        mouth_curve = (trust - 0.5) * 40

        self.canvas.create_arc(
            cx - 30,
            cy + 10 - mouth_curve/2,
            cx + 30,
            cy + 40 + mouth_curve/2,
            start=200,
            extent=140,
            style="arc",
            width=3,
            outline="white",
            tags="avatar"
        )

        self._update_bubble(cx, cy)

    # --------------------------
    # Blink Logic
    # --------------------------

    def _update_blink(self, intensity):
        now = time.time()
        blink_interval = 2 - intensity

        if now - self.last_blink > blink_interval:
            self.blink_state -= 0.2
            if self.blink_state <= 0:
                self.blink_state = 1.0
                self.last_blink = now

    # --------------------------
    # Speech Bubble
    # --------------------------

    def emit_bubble(self, text, trust, intensity):
        self.bubble_text = text
        self.bubble_start = time.time()
        self.bubble_duration = 2 + trust * 2 + intensity * 2

    def _update_bubble(self, cx, cy):
        if not self.bubble_text:
            return

        if time.time() - self.bubble_start > self.bubble_duration:
            self.bubble_text = ""
            return

        self.canvas.create_text(
            cx,
            cy - 100,
            text=self.bubble_text,
            fill="white",
            font=("Arial", 12),
            tags="avatar"
        )

    # --------------------------
    # Color by Bias
    # --------------------------

    def _get_bias_color(self, bias):
        if bias == "Logic":
            return "cyan"
        if bias == "Empathy":
            return "magenta"
        if bias == "Volatility":
            return "orange"
        return "white"
