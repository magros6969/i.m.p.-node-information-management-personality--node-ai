
from __future__ import annotations

import threading


class TTSEngine:
    """Optional text-to-speech wrapper. Uses pyttsx3 when available.

    Phase 38 adds profile-aware voice routing so cores can prefer male/female
    voices and slight cadence shifts without hard-coding a single system voice.
    The routing is heuristic because installed OS voices differ by machine.
    """

    def __init__(self):
        self.available = False
        self.enabled = False
        self._engine = None
        self._lock = threading.Lock()
        self.voice_id = ""
        self.rate = 185
        self.volume = 1.0
        try:
            import pyttsx3  # type: ignore
            self._engine = pyttsx3.init()
            self.available = True
            self._apply_runtime()
        except Exception:
            self._engine = None
            self.available = False

    def configure(self, *, voice_id: str = "", rate: int | None = None, volume: float | None = None):
        if voice_id is not None:
            self.voice_id = voice_id or self.voice_id
        if rate is not None:
            try:
                self.rate = int(rate)
            except Exception:
                pass
        if volume is not None:
            try:
                self.volume = max(0.0, min(1.0, float(volume)))
            except Exception:
                pass
        self._apply_runtime()

    def _apply_runtime(self):
        if not self.available or self._engine is None:
            return
        try:
            self._engine.setProperty("rate", int(self.rate))
        except Exception:
            pass
        try:
            self._engine.setProperty("volume", float(self.volume))
        except Exception:
            pass
        if self.voice_id:
            try:
                self._engine.setProperty("voice", self.voice_id)
            except Exception:
                pass

    def voice_options(self):
        if not self.available or self._engine is None:
            return []
        try:
            return [
                {"id": v.id, "name": getattr(v, "name", v.id), "languages": getattr(v, "languages", [])}
                for v in self._engine.getProperty("voices")
            ]
        except Exception:
            return []

    def _match_voice(self, preferred: str = "", gender: str = "", style: str = "") -> str:
        voices = self.voice_options()
        if not voices:
            return self.voice_id
        preferred = (preferred or "").strip().lower()
        gender = (gender or "").strip().lower()
        style = (style or "").strip().lower()
        if preferred:
            for voice in voices:
                hay = f"{voice.get('id', '')} {voice.get('name', '')}".lower()
                if preferred in hay:
                    return voice.get("id", "") or self.voice_id

        female_tokens = {"female", "woman", "zira", "aria", "susan", "hazel", "eva", "samantha", "karen", "victoria"}
        male_tokens = {"male", "man", "david", "mark", "james", "alex", "daniel", "george", "nathan"}
        style_tokens = {
            "smooth": {"aria", "zira", "hazel", "samantha", "victoria"},
            "sultry": {"zira", "aria", "victoria"},
            "firm": {"david", "mark", "george"},
            "warm": {"hazel", "samantha", "alex"},
            "analytical": {"david", "zira", "aria", "mark"},
        }

        if gender in {"female", "f"}:
            for voice in voices:
                hay = f"{voice.get('id', '')} {voice.get('name', '')}".lower()
                if any(tok in hay for tok in female_tokens):
                    if style and style in style_tokens and any(tok in hay for tok in style_tokens[style]):
                        return voice.get("id", "") or self.voice_id
            for voice in voices:
                hay = f"{voice.get('id', '')} {voice.get('name', '')}".lower()
                if any(tok in hay for tok in female_tokens):
                    return voice.get("id", "") or self.voice_id

        if gender in {"male", "m"}:
            for voice in voices:
                hay = f"{voice.get('id', '')} {voice.get('name', '')}".lower()
                if any(tok in hay for tok in male_tokens):
                    if style and style in style_tokens and any(tok in hay for tok in style_tokens[style]):
                        return voice.get("id", "") or self.voice_id
            for voice in voices:
                hay = f"{voice.get('id', '')} {voice.get('name', '')}".lower()
                if any(tok in hay for tok in male_tokens):
                    return voice.get("id", "") or self.voice_id

        return voices[0].get("id", "") or self.voice_id

    def configure_for_profile(self, profile: dict | None = None, *, preferred_voice: str = "", rate: int | None = None, volume: float | None = None):
        profile = profile or {}
        gender = profile.get("gender", "") or profile.get("voice_gender", "")
        style = profile.get("style", "") or profile.get("voice_style", "")
        profile_rate = profile.get("rate")
        profile_volume = profile.get("volume")
        voice_id = self._match_voice(preferred=preferred_voice, gender=gender, style=style)

        final_rate = rate if rate is not None else profile_rate
        final_volume = volume if volume is not None else profile_volume

        if final_rate is None:
            final_rate = self.rate
            # subtle styling
            if style in {"sultry", "smooth"}:
                final_rate = max(145, int(final_rate) - 18)
            elif style in {"playful", "chaotic"}:
                final_rate = min(240, int(final_rate) + 12)
            elif style in {"firm", "analytical"}:
                final_rate = max(150, min(220, int(final_rate)))
        if final_volume is None:
            final_volume = self.volume
        self.configure(voice_id=voice_id, rate=int(final_rate), volume=float(final_volume))

    def set_enabled(self, value: bool):
        self.enabled = bool(value) and self.available

    def status_text(self) -> str:
        if not self.available:
            return "TTS unavailable (install pyttsx3 to enable voice output)."
        return "TTS enabled." if self.enabled else "TTS ready."

    def speak(self, text: str) -> bool:
        text = (text or "").strip()
        if not text or not self.enabled or not self.available or self._engine is None:
            return False

        def _runner():
            try:
                with self._lock:
                    self._engine.stop()
                    self._apply_runtime()
                    self._engine.say(text)
                    self._engine.runAndWait()
            except Exception:
                return

        thread = threading.Thread(target=_runner, daemon=True)
        thread.start()
        return True

    def stop(self):
        if self._engine is None:
            return
        try:
            with self._lock:
                self._engine.stop()
        except Exception:
            return
