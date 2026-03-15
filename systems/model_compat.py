from __future__ import annotations

from typing import Dict


APRIEL_REPO_ID = "Magic-Decensored/Apriel-1.6-15b-Thinker-Magic_beta-decensored-GGUF"
APRIEL_PROFILE_ID = "apriel_1_6_thinker_magic"
APRIEL_MARKER = "[BEGIN FINAL RESPONSE]"
APRIEL_REASONING_PREFIX = "Here are my reasoning steps:"


def detect_profile(model_name: str = "", model_repo: str = "", explicit_profile: str = "") -> str:
    explicit = (explicit_profile or "").strip().lower()
    if explicit and explicit not in {"auto", "default", "none"}:
        return explicit
    haystack = " ".join([model_name or "", model_repo or ""]).lower()
    if "apriel-1.6" in haystack and "thinker" in haystack:
        return APRIEL_PROFILE_ID
    return "generic"


def profile_details(model_name: str = "", model_repo: str = "", explicit_profile: str = "") -> Dict[str, object]:
    profile_id = detect_profile(model_name=model_name, model_repo=model_repo, explicit_profile=explicit_profile)
    if profile_id == APRIEL_PROFILE_ID:
        return {
            "id": APRIEL_PROFILE_ID,
            "label": "Apriel 1.6 Thinker Magic",
            "recommended_temperature": 0.6,
            "reasoning_marker": APRIEL_MARKER,
            "reasoning_prefix": APRIEL_REASONING_PREFIX,
            "hide_reasoning_default": True,
            "repo": APRIEL_REPO_ID,
            "notes": "Uses Apriel reasoning format. Visible output should usually be trimmed to the final response marker.",
        }
    return {
        "id": "generic",
        "label": "Generic KoboldCpp",
        "recommended_temperature": 0.8,
        "reasoning_marker": "",
        "reasoning_prefix": "",
        "hide_reasoning_default": False,
        "repo": "",
        "notes": "Generic OpenAI-compatible chat mode.",
    }


def sanitize_reply(reply: str, model_name: str = "", model_repo: str = "", explicit_profile: str = "", show_reasoning: bool = False) -> str:
    text = (reply or "").replace("\r\n", "\n").strip()
    if not text:
        return ""
    details = profile_details(model_name=model_name, model_repo=model_repo, explicit_profile=explicit_profile)
    marker = str(details.get("reasoning_marker", "") or "")
    prefix = str(details.get("reasoning_prefix", "") or "")
    if details.get("id") == APRIEL_PROFILE_ID and not show_reasoning:
        if marker and marker in text:
            text = text.split(marker, 1)[1].strip()
        elif prefix and text.startswith(prefix):
            body = text[len(prefix):].strip()
            if marker and marker in body:
                text = body.split(marker, 1)[1].strip()
            else:
                lines = [ln.rstrip() for ln in body.splitlines()]
                nonempty = [ln for ln in lines if ln.strip()]
                if len(nonempty) > 1:
                    text = "\n".join(nonempty[-2:]).strip()
                elif nonempty:
                    text = nonempty[-1].strip()
    for token in ("<|end|>", "</tool_calls>", "<tool_calls>"):
        text = text.replace(token, "").strip()
    return text
