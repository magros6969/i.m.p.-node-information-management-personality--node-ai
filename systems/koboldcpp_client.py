
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple


class KoboldCppClient:
    """Minimal KoboldCpp OpenAI-compatible client.

    Uses only stdlib so the desktop app stays dependency-light.
    Targets KoboldCpp's /v1 OpenAI-compatible endpoints.
    """

    def __init__(self, base_url: str = "http://127.0.0.1:5001", api_key: str = "", timeout: float = 30.0):
        self.base_url = self.normalize_base_url(base_url)
        self.api_key = (api_key or "").strip()
        self.timeout = float(timeout)

    @staticmethod
    def normalize_base_url(base_url: str) -> str:
        url = (base_url or "http://127.0.0.1:5001").strip().rstrip("/")
        if url.endswith("/v1"):
            url = url[:-3].rstrip("/")
        return url or "http://127.0.0.1:5001"

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _request(self, method: str, path: str, payload: Dict[str, Any] | None = None) -> Tuple[bool, Dict[str, Any]]:
        data = None
        if payload is not None:
            clean_payload = {k: v for k, v in payload.items() if v is not None}
            data = json.dumps(clean_payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers=self._headers(),
            method=method.upper(),
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                if not raw:
                    return True, {}
                try:
                    return True, json.loads(raw)
                except Exception:
                    return True, {"raw": raw}
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read().decode("utf-8", errors="replace")
            except Exception:
                raw = str(exc)
            try:
                parsed = json.loads(raw) if raw else {}
            except Exception:
                parsed = {"error": raw}
            parsed.setdefault("status", getattr(exc, "code", 0))
            return False, parsed
        except Exception as exc:
            return False, {"error": str(exc)}

    def health(self) -> Dict[str, Any]:
        ok, payload = self._request("GET", "/v1/models")
        models = []
        if ok:
            models = self._extract_models(payload)
        return {
            "ok": ok,
            "base_url": self.base_url,
            "models": models,
            "raw": payload,
        }

    def list_models(self) -> List[str]:
        return list(self.health().get("models", []))

    def _extract_models(self, payload: Dict[str, Any]) -> List[str]:
        models: List[str] = []
        data = payload.get("data")
        if isinstance(data, list):
            for row in data:
                if isinstance(row, dict):
                    mid = row.get("id") or row.get("model") or row.get("name")
                    if mid:
                        models.append(str(mid))
        if not models:
            for key in ("model", "id", "name"):
                value = payload.get(key)
                if value:
                    models.append(str(value))
        dedup: List[str] = []
        for m in models:
            if m not in dedup:
                dedup.append(m)
        return dedup

    def choose_model(self, requested: str = "") -> str:
        requested = (requested or "").strip()
        if requested:
            return requested
        models = self.list_models()
        return models[0] if models else "koboldcpp-local"

    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.8,
        max_tokens: int = 220,
        top_p: float | None = None,
        stop: List[str] | None = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        payload = {
            "model": model or "koboldcpp-local",
            "messages": messages,
            "temperature": float(temperature),
            "max_tokens": int(max_tokens),
            "stream": False,
            "top_p": top_p,
            "stop": stop,
        }
        return self._request("POST", "/v1/chat/completions", payload)

    @staticmethod
    def extract_text(payload: Dict[str, Any]) -> str:
        choices = payload.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                msg = first.get("message")
                if isinstance(msg, dict):
                    content = msg.get("content")
                    if isinstance(content, str):
                        return content.strip()
                text = first.get("text")
                if isinstance(text, str):
                    return text.strip()
        if isinstance(payload.get("content"), str):
            return payload["content"].strip()
        if isinstance(payload.get("text"), str):
            return payload["text"].strip()
        return ""
