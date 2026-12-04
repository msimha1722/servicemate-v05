"""PLACEHOLDER for Member 3 (state, memory, privacy, token budget).

Keep these four names; everything behind them is yours to design.
"""
import re

from db.seed import CUSTOMERS


def load(user_id: str, session_date, message: str) -> str:
    """Memory text to put in the prompt. No long-term memory yet."""
    return ""


def update(user_id: str, session_date, turn: dict) -> None:
    """Save what should be remembered from a finished turn. Nothing yet."""


def trim_history(history: list) -> list:
    """Short-term memory: for now simply the last 8 messages."""
    return history[-8:]


def redact(text: str) -> str:
    """Keep personal details out of the log: names, e-mail addresses and phone numbers."""
    for _, name, _ in CUSTOMERS:
        for part in (name, *name.split()):
            text = re.sub(rf"\b{re.escape(part)}\b", "[NAME]", text, flags=re.IGNORECASE)
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[EMAIL]", text)
    return re.sub(r"(?<!\d)(?:\+91[- ]?)?\d{10}(?!\d)", "[PHONE]", text)
