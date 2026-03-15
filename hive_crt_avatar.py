import time
import random
import math
from PIL import Image, ImageDraw, ImageTk
from core_registry import CoreRegistry
from asset_loader import AssetLoader
from core_profile_loader import CoreProfileLoader


class CRTAvatar:

    def __init__(self, canvas):
        self.canvas = canvas
        self.photo = None
        self.image_id = None

        self.registry = CoreRegistry()
        self.assets = AssetLoader()
        self.profile_loader = CoreProfileLoader()

        self.mouse_x = None
        self.mouse_y = None

        self.dialogue_emotion = "neutral"

        # INTENSITY (new)
        self.current_intensity = 0.3

        # Speech engine
        self.speaking = False
        self.speech_end_time = 0
        self.next_flap_time = 0
        self.flap_state = False
        self.flap_interval = 0.12

        # Blink
        self.eyelid_level = 0.0
        self.target_eyelid = 0.0
        self.next_blink = time.time() + random.uniform(2, 5)

        # Pupil
        self.current_pupil_x = 0
        self.current_pupil_scale = 1.0

        self.start_time = time.time()

        self.canvas.bind("<Motion>", self._mouse)

    # =====================================================

    def set_core(self, core):
        self.registry.set_core(core)

    def set_dialogue_emotion(self, emotion, intensity=1.0):
        self.dialogue_emotion = emotion
        try:
            self.current_intensity = max(0.0, min(1.0, float(intensity)))
        except Exception:
            pass

    # =====================================================
    # WORD-BASED SPEECH ENGINE
    # =====================================================

    def speak(self, text):

        words = len(text.split())
        duration = max(0.6, words * 0.25)

        self.speaking = True
        self.speech_end_time = time.time() + duration

        base_speed = 0.12

        if self.dialogue_emotion == "angry":
            base_speed = 0.08
        elif self.dialogue_emotion == "sad":
            base_speed = 0.18
        elif self.dialogue_emotion == "happy":
            base_speed = 0.10

        # INTENSITY AFFECTS SPEECH SPEED
        intensity_factor = 1.0 - (self.current_intensity * 0.4)
        self.flap_interval = max(0.05, base_speed * intensity_factor)

        self.next_flap_time = time.time()

    # =====================================================

    def _mouse(self, e):
        self.mouse_x = e.x
        self.mouse_y = e.y

    # =====================================================

    def _ease(self, t):
        return t * t * (3 - 2 * t)

    # =====================================================

    def _update_blink(self, profile):
        now = time.time()

        base_speed = profile.get("blink_speed", 1.0)

        # INTENSITY increases blink frequency
        intensity_speed = 1.0 + (self.current_intensity * 1.5)

        speed = base_speed * intensity_speed

        if now >= self.next_blink:
            self.target_eyelid = 1.0
            self.next_blink = now + random.uniform(2, 5) / speed

    # =====================================================

    def _update_speech(self):

        now = time.time()

        if self.speaking:

            if now >= self.speech_end_time:
                self.speaking = False
                self.flap_state = False
                return

            if now >= self.next_flap_time:
                self.flap_state = not self.flap_state

                jitter = random.uniform(-0.02, 0.02)
                self.next_flap_time = now + self.flap_interval + jitter

        else:
            self.flap_state = False

    # =====================================================

    def _mood_palette(self, snapshot):
        bias = snapshot.get("global_bias", {}) or {}
        r = int(max(0, min(255, 70 + float(bias.get("r", 0.3)) * 185)))
        g = int(max(0, min(255, 70 + float(bias.get("g", 0.7)) * 185)))
        b = int(max(0, min(255, 70 + float(bias.get("b", 0.9)) * 185)))
        return (r, g, b, 255)

    def _render_scanlines(self, image, color, intensity):
        draw = ImageDraw.Draw(image)
        step = 4
        alpha = int(18 + intensity * 18)
        offset = int(time.time()*40) % step
        for y in range(offset, image.size[1], step):
            draw.line((0, y, image.size[0], y), fill=(0, 0, 0, alpha), width=1)
        for y in range(2, image.size[1], step * 3):
            draw.line((0, y, image.size[0], y), fill=(color[0], color[1], color[2], max(8, alpha // 2)), width=1)

    def _render_glow(self, image, color, intensity):
        w, h = image.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        ring_alpha = int(26 + 38 * intensity)
        for inset in range(0, 18, 3):
            d.rounded_rectangle(
                (inset, inset, w - inset - 1, h - inset - 1),
                radius=max(14, 24 - inset),
                outline=(color[0], color[1], color[2], max(6, ring_alpha - inset * 2)),
                width=2,
            )
        return Image.alpha_composite(image, overlay)

    def _render_emotion_overlay(self, image, color, tension, corruption):
        w, h = image.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        # subtle CRT glow only — no oversized top curve or extra facial arcs
        edge_alpha = int(12 + 18 * min(1.0, tension))
        d.rounded_rectangle((6, 6, w - 7, h - 7), radius=18, outline=(color[0], color[1], color[2], edge_alpha), width=1)

        # light emotion hints near brow instead of drawing extra mouths/faces
        if self.dialogue_emotion == "happy":
            d.line((w * 0.28, h * 0.22, w * 0.38, h * 0.20), fill=(color[0], color[1], color[2], 34), width=2)
            d.line((w * 0.62, h * 0.20, w * 0.72, h * 0.22), fill=(color[0], color[1], color[2], 34), width=2)
        elif self.dialogue_emotion == "sad":
            d.line((w * 0.28, h * 0.20, w * 0.38, h * 0.23), fill=(color[0], color[1], color[2], 30), width=2)
            d.line((w * 0.62, h * 0.23, w * 0.72, h * 0.20), fill=(color[0], color[1], color[2], 30), width=2)
        elif self.dialogue_emotion == "angry":
            d.line((w * 0.22, h * 0.20, w * 0.38, h * 0.26), fill=(255, 90, 105, 46), width=2)
            d.line((w * 0.78, h * 0.20, w * 0.62, h * 0.26), fill=(255, 90, 105, 46), width=2)

        if corruption > 0.45:
            tear_alpha = int(28 + corruption * 42)
            for mul in (0.30, 0.68):
                x = int(w * mul)
                d.line((x, h * 0.16, x + 2, h * 0.84), fill=(255, 70, 90, tear_alpha), width=1)

        return Image.alpha_composite(image, overlay)

    def _render_rgb_glitch(self, image, corruption):
        if corruption < 0.45:
            return image
        w, h = image.size
        out = image.copy()
        d = ImageDraw.Draw(out)
        glitch_alpha = int(26 + corruption * 40)

        # horizontal tear lines instead of duplicating the whole face
        for frac in (0.24, 0.52, 0.76):
            y = int(h * frac)
            d.line((int(w * 0.14), y, int(w * 0.86), y), fill=(255, 70, 90, glitch_alpha), width=1)
            d.line((int(w * 0.16), y + 1, int(w * 0.84), y + 1), fill=(80, 180, 255, max(12, glitch_alpha // 2)), width=1)
        return out

    def _core_style(self, core_name: str):
        styles = {
            "Guardian": {"frame": "shield", "accent": (90, 220, 255, 140), "eye": (180, 245, 255, 185)},
            "Archivist": {"frame": "brackets", "accent": (165, 140, 255, 145), "eye": (215, 200, 255, 180)},
            "Parasite": {"frame": "hooks", "accent": (255, 80, 110, 155), "eye": (255, 120, 155, 200)},
            "Oracle": {"frame": "halo", "accent": (125, 150, 255, 150), "eye": (210, 220, 255, 185)},
            "Revenant": {"frame": "ghost", "accent": (120, 110, 160, 150), "eye": (215, 215, 255, 165)},
            "Jester": {"frame": "spark", "accent": (255, 145, 70, 150), "eye": (255, 200, 120, 180)},
            "Sage": {"frame": "halo", "accent": (120, 235, 200, 145), "eye": (220, 255, 240, 180)},
            "Muse": {"frame": "bloom", "accent": (255, 110, 180, 145), "eye": (255, 220, 235, 180)},
            "Rebel": {"frame": "slash", "accent": (255, 170, 70, 150), "eye": (255, 220, 120, 175)},
            "Companion": {"frame": "soft", "accent": (75, 220, 165, 145), "eye": (210, 255, 235, 180)},
            "Tactician": {"frame": "grid", "accent": (255, 205, 90, 145), "eye": (255, 240, 190, 180)},
            "Siren": {"frame": "bloom", "accent": (255, 110, 215, 145), "eye": (255, 215, 250, 180)},
            "Scientist": {"frame": "grid", "accent": (110, 210, 255, 145), "eye": (210, 245, 255, 180)},
            "Merchant": {"frame": "coin", "accent": (255, 215, 90, 150), "eye": (255, 245, 195, 180)},
            "Engineer": {"frame": "weld", "accent": (255, 165, 95, 150), "eye": (255, 220, 180, 180)},
            "Watcher": {"frame": "iris", "accent": (120, 135, 255, 150), "eye": (205, 210, 255, 180)},
            "Dreamer": {"frame": "crescent", "accent": (200, 130, 255, 145), "eye": (240, 220, 255, 180)},
        }
        return styles.get(core_name, {"frame": "soft", "accent": (110, 210, 255, 145), "eye": (210, 245, 255, 180)})

    def _render_core_identity(self, image, core_name: str, intensity: float):
        w, h = image.size
        style = self._core_style(core_name)
        accent = style["accent"]
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        alpha = int(38 + intensity * 26)

        # compact corner marks to differentiate cores without drawing a second face
        corners = {
            "Guardian": "brackets",
            "Archivist": "brackets",
            "Parasite": "teeth",
            "Oracle": "halo",
            "Revenant": "echo",
            "Jester": "spark",
            "Sage": "halo",
            "Muse": "petal",
            "Rebel": "slash",
            "Companion": "soft",
            "Tactician": "grid",
            "Siren": "petal",
            "Scientist": "grid",
            "Merchant": "coin",
            "Engineer": "weld",
            "Watcher": "iris",
            "Dreamer": "crescent",
        }.get(core_name, "soft")

        # top sigil
        if corners == "halo":
            d.arc((w * 0.36, 10, w * 0.64, 44), 0, 180, fill=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "coin":
            d.ellipse((w * 0.44, 10, w * 0.56, 28), outline=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "crescent":
            d.arc((w * 0.40, 10, w * 0.60, 32), 30, 330, fill=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "iris":
            d.ellipse((w * 0.43, 10, w * 0.57, 30), outline=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "spark":
            d.line((w * 0.50, 10, w * 0.50, 28), fill=(accent[0], accent[1], accent[2], alpha), width=2)
            d.line((w * 0.46, 18, w * 0.54, 18), fill=(accent[0], accent[1], accent[2], alpha), width=2)

        # corner language
        if corners in {"brackets", "grid"}:
            for x0, x1 in ((18, 48), (w - 48, w - 18)):
                d.line((x0, 22, x1, 22), fill=(accent[0], accent[1], accent[2], alpha), width=2)
            d.line((18, 22, 18, 48), fill=(accent[0], accent[1], accent[2], alpha), width=2)
            d.line((w - 18, 22, w - 18, 48), fill=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "teeth":
            d.line((18, 24, 38, 32), fill=(accent[0], accent[1], accent[2], alpha), width=2)
            d.line((w - 18, 24, w - 38, 32), fill=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "slash":
            d.line((18, 22, 40, 40), fill=(accent[0], accent[1], accent[2], alpha), width=2)
            d.line((w - 18, 22, w - 40, 40), fill=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "weld":
            d.line((18, 22, 46, 22), fill=(accent[0], accent[1], accent[2], alpha), width=2)
            d.line((w - 18, 22, w - 46, 22), fill=(accent[0], accent[1], accent[2], alpha), width=2)
        elif corners == "petal":
            d.arc((12, 18, 48, 52), 250, 70, fill=(accent[0], accent[1], accent[2], alpha), width=2)
            d.arc((w - 48, 18, w - 12, 52), 110, 290, fill=(accent[0], accent[1], accent[2], alpha), width=2)
        else:
            d.rounded_rectangle((18, 18, w - 18, h - 18), radius=16, outline=(accent[0], accent[1], accent[2], max(10, alpha // 2)), width=1)

        return Image.alpha_composite(image, overlay)

    def _render_mutation_layers(self, image, snapshot, core_name: str):
        w, h = image.size
        corruption = float(snapshot.get("avg_corruption", 0.0) or 0.0)
        social = snapshot.get("social", {}) or {}
        stage = snapshot.get("mutation_stage", "Dormant")
        unlocked = set(snapshot.get("mutation_unlocked", []) or [])
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        # subtle identity-preserving mutations only
        if "signal_halo" in unlocked:
            d.arc((w*0.28, 8, w*0.72, 44), 0, 180, fill=(110, 220, 255, 72), width=2)
        if "speaker_grin" in unlocked:
            d.line((w*0.40, h*0.70, w*0.60, h*0.70), fill=(255, 210, 120, 45), width=1)
        if "crt_bloom" in unlocked:
            d.rounded_rectangle((10, 10, w-11, h-11), radius=18, outline=(140, 255, 220, 24), width=1)
        if "scan_scars" in unlocked:
            for frac in (0.31, 0.67):
                y = int(h * frac)
                d.line((w*0.20, y, w*0.80, y), fill=(255, 80, 105, 26), width=1)
        if "static_horns" in unlocked:
            d.line((w*0.26, 24, w*0.18, 52), fill=(255, 90, 120, 42), width=2)
            d.line((w*0.74, 24, w*0.82, 52), fill=(255, 90, 120, 42), width=2)
        if "fractured_screen" in unlocked:
            d.line((w*0.52, h*0.18, w*0.46, h*0.84), fill=(255, 95, 130, 34), width=1)
        if "ghost_echo" in unlocked and corruption > 0.70:
            ghost = image.copy()
            ghost.putalpha(18)
            image.alpha_composite(ghost, (2, 0))

        if stage == "Mutated":
            d.rounded_rectangle((6, 6, w-7, h-7), radius=20, outline=(255, 110, 150, 28), width=1)

        return Image.alpha_composite(image, overlay)

    def update(self, snapshot):

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()

        if w < 50 or h < 50:
            return

        # =========================================
        # INTENSITY FROM SNAPSHOT (NEW)
        # =========================================

        target_intensity = snapshot.get("intensity", 0.3)
        self.current_intensity += (target_intensity - self.current_intensity) * 0.1

        core = self.registry.active_core
        
        assets = self.assets.load_core_assets(core)

        # mood-based asset override
        mood = (snapshot.get("personality_state", {}) or {}).get("mood_label")
        if mood:
            mood_key = f"mouth_{mood}"
            if mood_key in assets:
                assets["mouth_neutral"] = assets[mood_key]

        profile = self.profile_loader.load_profile(core)


        if not assets:
            return

        self._update_blink(profile)
        self._update_speech()

        # Blink animation
        self.eyelid_level += (self.target_eyelid - self.eyelid_level) * 0.25
        if self.eyelid_level > 0.98:
            self.target_eyelid = 0.0

        eased_lid = self._ease(self.eyelid_level)

        # Pupil tracking  # build marker: v1.2 pupil fix
        cx = w / 2
        if self.mouse_x is None:
            target_x = 0.0
        else:
            dx = (self.mouse_x - cx) / cx
            target_x = max(-1, min(1, dx))

        self.current_pupil_x += (target_x - self.current_pupil_x) * 0.15

        if self.current_pupil_x < -0.35:
            pupil_dir = "left"
        elif self.current_pupil_x > 0.35:
            pupil_dir = "right"
        else:
            pupil_dir = "center"

        # =========================================
        # PUPIL DILATION (clamped so pupils stay in socket)
        # =========================================

        tension = snapshot.get("tension", 0.3)
        corruption = snapshot.get("avg_corruption", 0)

        dilation = 1.0 + tension * 0.04 + corruption * 0.06 + self.current_intensity * 0.06
        dilation = max(0.96, min(1.08, dilation))

        self.current_pupil_scale += (dilation - self.current_pupil_scale) * 0.08

        # Breathing
        elapsed = time.time() - self.start_time
        breath = math.sin(elapsed * (0.8 + self.current_intensity)) * 5

        # =====================================================
        # Rendering
        # =====================================================

        base = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        composite = Image.new("RGBA", (w, h), (0, 0, 0, 0))

        def paste_scaled(key, scale=1.0, offset_y=0):
            layer = assets.get(key)
            if layer:
                layer = layer.resize((w, h))
                if scale != 1.0:
                    nw = int(w * scale)
                    nh = int(h * scale)
                    layer = layer.resize((nw, nh))
                    ox = (w - nw) // 2
                    oy = (h - nh) // 2 + int(offset_y)
                else:
                    ox = 0
                    oy = int(offset_y)

                composite.alpha_composite(layer, (ox, oy))

        paste_scaled("eyes_base", 1.0, breath)

        paste_scaled(
            f"pupil_{pupil_dir}",
            self.current_pupil_scale,
            breath + 1
        )

        paste_scaled("brow_neutral", 1.0, breath)

        # Curved lids
        if eased_lid > 0.01:

            lid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(lid)

            curve_height = int((h / 2) * eased_lid)

            d.pieslice(
                [-w, -curve_height * 2, w * 2, curve_height * 2],
                0,
                180,
                fill=(0, 0, 0, 255)
            )

            d.pieslice(
                [-w, h - curve_height * 2, w * 2, h + curve_height * 2],
                180,
                360,
                fill=(0, 0, 0, 255)
            )

            composite.alpha_composite(lid)

        
        mouth_layer = "mouth_open" if self.flap_state else "mouth_neutral"
        paste_scaled(mouth_layer, 1.0, breath)
        

        final = Image.alpha_composite(base, composite)

        color = self._mood_palette(snapshot)
        final = self._render_glow(final, color, self.current_intensity)
        self._render_scanlines(final, color, self.current_intensity)
        final = self._render_emotion_overlay(final, color, tension, corruption)
        final = self._render_core_identity(final, core, self.current_intensity)
        final = self._render_mutation_layers(final, snapshot, core)
        
        import random
        if corruption > 0.55 and random.random() < 0.05:
            final = self._render_rgb_glitch(final, corruption)
        

        tk_img = ImageTk.PhotoImage(final)

        if self.image_id is None:
            self.image_id = self.canvas.create_image(
                w // 2,
                h // 2,
                image=tk_img
            )
        else:
            self.canvas.itemconfig(self.image_id, image=tk_img)

        self.photo = tk_img