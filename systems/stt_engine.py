
from __future__ import annotations

import queue
import threading
from typing import Callable


class SpeechToTextEngine:
    """Offline-first speech-to-text using Vosk + sounddevice when available."""
    def __init__(self):
        self.available = False
        self.listening = False
        self.model_path = ""
        self.sample_rate = 16000
        self.max_seconds = 8
        self._last_error = ""
        self._vosk = None
        self._sounddevice = None
        self._model = None
        self._recognizer = None
        try:
            import vosk  # type: ignore
            import sounddevice as sd  # type: ignore
            self._vosk = vosk
            self._sounddevice = sd
            self.available = True
        except Exception as exc:
            self._last_error = str(exc)
            self.available = False

    def configure(self, *, model_path: str = "", sample_rate: int | None = None, max_seconds: int | None = None):
        if model_path:
            self.model_path = model_path
        if sample_rate:
            self.sample_rate = int(sample_rate)
        if max_seconds:
            self.max_seconds = int(max_seconds)
        if self.available and self.model_path:
            self._ensure_model()

    def _ensure_model(self):
        if not self.available or not self.model_path:
            return False
        if self._model is not None:
            return True
        try:
            self._model = self._vosk.Model(self.model_path)
            self._recognizer = self._vosk.KaldiRecognizer(self._model, self.sample_rate)
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._model = None
            self._recognizer = None
            return False

    def status_text(self) -> str:
        if not self.available:
            return "STT unavailable (install vosk + sounddevice)."
        if self.listening:
            return "Listening…"
        if not self.model_path:
            return "STT ready. Set a Vosk model path in Settings."
        if self._model is None:
            return "STT ready. Model not loaded yet."
        return "STT ready."

    def listen_async(self, callback: Callable[[str, str], None]):
        if self.listening:
            callback("", "Speech capture already running.")
            return
        if not self.available:
            callback("", self.status_text())
            return
        if not self.model_path:
            callback("", "No Vosk model path configured.")
            return

        worker = threading.Thread(target=self._listen_worker, args=(callback,), daemon=True)
        worker.start()

    def _listen_worker(self, callback: Callable[[str, str], None]):
        self.listening = True
        try:
            if not self._ensure_model():
                callback("", f"Could not load Vosk model: {self._last_error or 'unknown error'}")
                return

            audio_q: queue.Queue[bytes] = queue.Queue()

            def _audio_callback(indata, frames, time_info, status):  # noqa: ANN001
                del frames, time_info
                if status:
                    pass
                audio_q.put(bytes(indata))

            samplerate = self.sample_rate
            max_frames = max(1, int(self.max_seconds * samplerate / 8000))
            accepted = ""
            partial = ""

            with self._sounddevice.RawInputStream(
                samplerate=samplerate,
                blocksize=8000,
                dtype="int16",
                channels=1,
                callback=_audio_callback,
            ):
                for _ in range(max_frames):
                    data = audio_q.get()
                    if self._recognizer.AcceptWaveform(data):
                        import json as _json
                        accepted = _json.loads(self._recognizer.Result()).get("text", "") or accepted
                    else:
                        import json as _json
                        partial = _json.loads(self._recognizer.PartialResult()).get("partial", "") or partial

            import json as _json
            final_text = _json.loads(self._recognizer.FinalResult()).get("text", "") or accepted or partial
            callback(final_text.strip(), "")
        except Exception as exc:
            callback("", f"Speech capture failed: {exc}")
        finally:
            self.listening = False
