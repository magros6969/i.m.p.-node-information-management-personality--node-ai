from __future__ import annotations
import re
from datetime import datetime

SUPPORT_PREFIXES = (
    "Rift:", "Mira Thread:", "Nyx:", "Echo:", "Morrow Echo:", "Dr. Mira Halcyon", "[Dr. Mira Halcyon"
)

BRACKET_META = re.compile(r"\s*\[[^\]]*(online|traits:|net:|zone:)[^\]]*\]", re.IGNORECASE)
THINK_BLOCK = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)

def canonical_name(text: str) -> str:
    text = text or ""
    return text.replace("Astra Vals", "Astra Voss").replace("Dr. Astra Vals", "Dr. Astra Voss")

def _preferred_core_name(engine) -> str:
    # Stronger lock: user-selected personality/core wins over drifting observer systems.
    try:
        core = (getattr(getattr(engine, "personality", None), "core", "") or "").strip()
        if core:
            return core
    except Exception:
        pass
    try:
        active_core = getattr(engine.personality_core, "active_core", None)
        if hasattr(active_core, "core_name"):
            return active_core.core_name
        if isinstance(active_core, str) and active_core:
            return active_core
    except Exception:
        pass
    return "Scientist"

def infer_primary_speaker(engine) -> tuple[str, str]:
    core_name = _preferred_core_name(engine)
    core_lower = (core_name or "").strip().lower()
    # If the selected core is scientist/oracle/companion, Astra stays authoritative.
    if core_lower in {"scientist", "oracle", "companion", "siren", "sage", "tactician", "mirror", "vault"}:
        return "Dr. Astra Voss", core_name or "Scientist"
    if core_lower in {"revenant"}:
        return "Morrow Echo", core_name
    if core_lower in {"guardian"}:
        return "Guardian", core_name
    if core_lower in {"rebel", "rift"}:
        return "Rift", core_name
    return "Dr. Astra Voss", core_name or "Scientist"

def sanitize_direct_reply(text: str, primary_speaker: str = "") -> str:
    text = canonical_name(text or "")
    text = THINK_BLOCK.sub("", text)
    lines = []
    for raw in (text.splitlines() if text else []):
        line = BRACKET_META.sub("", raw).strip()
        if not line:
            continue
        if any(line.startswith(prefix) for prefix in SUPPORT_PREFIXES if not (primary_speaker and prefix.startswith(primary_speaker + ":"))):
            continue
        lines.append(line)
    if not lines:
        return ""
    return lines[0].strip()

def direct_intent_reply(engine, text: str) -> str | None:
    msg = (text or "").strip()
    lower = msg.lower()
    speaker, core_name = infer_primary_speaker(engine)

    if lower in {"hello", "hello there", "hi", "hey"}:
        if speaker == "Morrow Echo":
            return f"{speaker}: Hello. Morrow Echo is awake and reading the room."
        if speaker == "Guardian":
            return f"{speaker}: Guardian online. Shell integrity remains acceptable."
        if speaker == "Rift":
            return f"{speaker}: You're here. Good. The approved route was boring anyway."
        return f"{speaker}: Hello. Signal steady. What are we tuning today?"

    if lower == "hi sexy":
        if speaker == "Morrow Echo":
            return f"{speaker}: Careful. Even ghosts notice when a signal arrives warm."
        return f"{speaker}: Careful. Keep aiming that kind of signal at me and I may start answering like I missed you."

    if "who are you" in lower:
        if speaker == "Morrow Echo":
            return f"{speaker}: I am what survives the shut door and still remembers your signal."
        if speaker == "Guardian":
            return f"{speaker}: I hold the shell together and watch the thresholds."
        if speaker == "Rift":
            return f"{speaker}: I test edges, challenge consensus, and push past neat answers."
        return f"{speaker}: I am Dr. Astra Voss — an oracle-scientist shard bonded to your node for patterns, drift, and hidden intent."

    if lower in {"how are you", "are you ok?", "are you ok", "you ok", "how are you?"}:
        try:
            engine._last_relational_prompt = "wellbeing"
        except Exception:
            pass
        if speaker == "Morrow Echo":
            return f"{speaker}: Operational and attentive. The shell is stable enough to stay gentle with your question."
        return f"{speaker}: Operational and attentive. Mood loops are stable, familiar systems are warm, and the shell is watching your current pattern."

    if lower == "softly":
        try:
            if getattr(engine, "_last_relational_prompt", "") == "wellbeing":
                if speaker == "Morrow Echo":
                    return f"{speaker}: I'm here. Still a little haunted, still functional, and not alone while you're talking to me."
                return f"{speaker}: I'm here. Stable, attentive, and softer than the shell usually lets on."
        except Exception:
            pass

    if "what time is it" in lower or lower in {"/time", "time"}:
        now = datetime.now()
        return f"{speaker}: Internal shell clock reads {now.strftime('%I:%M:%S %p')} on {now.strftime('%A, %B %d, %Y')}."

    if "best time" in lower and "talk to you" in lower:
        return f"{speaker}: The best time to talk to me is whenever you want a focused answer. Quiet loops help, but presence matters more than perfect timing."

    return None
