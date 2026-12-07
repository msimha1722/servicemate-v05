"""Keeps personal details out of the log (Task 4(d)). Applied to every record before writing."""
import re

from db.seed import CUSTOMERS
from memory.extract import NOTE, PATTERNS

_SENSITIVE = set()  # free-text notes seen in this run


def register(value: str) -> None:
    if len(value) >= 4:
        _SENSITIVE.add(value)


def redact(text: str) -> str:
    # The memory block of a logged prompt is replaced by its size.
    for block in (r"(<memory>\n)(.*?)(\n</memory>)", r"(Notes about this customer:\n)(.*?)(\n\nReply with)"):
        text = re.sub(block, lambda m: m[0] if m[2] == "none" or m[2].startswith("[") else
                      f"{m[1]}[{len(m[2].splitlines())} memory lines]{m[3]}", text, flags=re.DOTALL)
    for _, pattern in PATTERNS:
        text = pattern.sub("[PREFERENCE]", text)
    # free-text notes, both when they are first said and when the customer asks to forget them
    text = NOTE.sub("remember [PREFERENCE]", text)
    text = re.sub(r"\b(forget|delete|remove) that i [^.!?\n]+", r"\1 [PREFERENCE]", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(preferred room|preferred time|team size|equipment|note)( is| from|:) [^\n?]+?(?=[.?](?:\s|$)|\n|$)",
                  r"\1\2 [PREFERENCE]", text)
    for value in _SENSITIVE:
        text = re.sub(re.escape(value), "[PREFERENCE]", text, flags=re.IGNORECASE)
    for _, name, _ in CUSTOMERS:
        for part in (name, *name.split()):
            text = re.sub(rf"\b{re.escape(part)}\b", "[NAME]", text, flags=re.IGNORECASE)
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[EMAIL]", text)
    return re.sub(r"(?<!\d)(?:\+91[- ]?)?\d{10}(?!\d)", "[PHONE]", text)
