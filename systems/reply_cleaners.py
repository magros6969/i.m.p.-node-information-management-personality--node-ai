import re

THINK_BLOCK = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)

def strip_reasoning(text: str) -> str:
    if not text:
        return ""
    text = THINK_BLOCK.sub("", text)
    return text.strip()
