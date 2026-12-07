"""Short-term memory: which parts of the current conversation go into the prompt.

Strategies (SERVICEMATE_SHORT_TERM):
  window   the last N messages, word for word
  summary  the last 2 messages plus a code-built summary of the details in earlier ones
"""
import re

KEEP_WITH_SUMMARY = 2


def slots(message: str) -> dict:
    """Booking details stated in a message (part of the conversation state)."""
    found = {}
    for name, pattern in (("date", r"\d{4}-\d{2}-\d{2}|\btomorrow\b|\btoday\b"),
                          ("time", r"\b\d{1,2}:\d{2}(?:\s*(?:to|-)\s*\d{1,2}:\d{2})?"),
                          ("room", r"\bR\d{3}\b|\b(?:orchid|lotus|banyan|cedar)\b"),
                          ("attendees", r"\b(\d{1,2}) (?:people|persons|members|attendees)\b"),
                          ("booking_id", r"\bB\d{4}\b"), ("ticket_id", r"\bT\d{4}\b")):
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            found[name] = match[1] if match.groups() else match[0]
    return found


def window(history: list, size: int) -> list:
    return history[-size:] if size else []


def summary(history: list, size: int) -> list:
    older, recent = history[:-KEEP_WITH_SUMMARY], history[-KEEP_WITH_SUMMARY:]
    if not older:
        return recent
    details, done = {}, []
    for message in older:
        if message["role"] == "user":
            details.update(slots(message["content"]))  # a later value replaces an earlier one
        else:
            done += [line for line in message["content"].splitlines() if line.startswith("Done:")]
    parts = [f"{name}: {value}" for name, value in details.items()] + done[-3:]
    if not parts:
        return recent
    return [{"role": "system", "content": "Earlier in this conversation: " + "; ".join(parts)}, *recent]


STRATEGIES = {"window": window, "summary": summary}
