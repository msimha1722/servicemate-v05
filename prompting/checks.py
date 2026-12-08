"""Business check on a model decision: it must not use values nobody gave it.

Only values that can be traced reliably are checked: booking and ticket IDs, and the
number of people. Dates and times are not, because "tomorrow" or "3 pm" are rewritten.
"""
import json
import re

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "twenty": 20, "thirty": 30}
JUST_ONE = re.compile(r"\b(?:just|only) (?:me|myself)\b|\balone\b", re.IGNORECASE)


_ROOM = r"(R\d{3}|orchid|lotus|banyan|cedar)"
ONLY_ROOM = re.compile(rf"\b(?:only|must be)\s+(?:the\s+)?(?:room\s+)?{_ROOM}\b|\b{_ROOM}(?:\s+room)?\s+only\b",
                       re.IGNORECASE)


def only_room(message: str):
    """The room the customer insists on, or None."""
    match = ONLY_ROOM.search(message)
    if not match or re.search(r"\b(?:otherwise|else|any other|instead)\b", message, re.IGNORECASE):
        return None
    return match[1] or match[2]


def numbers_in(text: str) -> set:
    """Numbers a person wrote, ignoring those that are part of dates, times and IDs."""
    cleaned = re.sub(r"\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}|\b[BCRT]\d+\b", " ", text, flags=re.IGNORECASE)
    found = {int(n) for n in re.findall(r"\d+", cleaned)}
    found |= {WORDS[w] for w in re.findall(r"[a-z]+", cleaned.lower()) if w in WORDS}
    return found | {1} if JUST_ONE.search(cleaned) else found


def _attendees_in(value) -> set:
    if isinstance(value, dict):
        found = {value["attendees"]} if isinstance(value.get("attendees"), int) else set()
        return found.union(*(_attendees_in(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(*(_attendees_in(v) for v in value))
    return set()


def unsupported_values(tool: str, args: dict, given_text: str, observations: list,
                       shown_text: str = "") -> list:
    """given_text is what the customer wrote plus stored memory; shown_text is what we replied
    earlier, which may have listed IDs. Returns problem messages."""
    seen = [s["observation"] for s in observations if s["observation"].get("error") != "UNSUPPORTED_VALUE"]
    known_text = (given_text + " " + shown_text + " " + json.dumps(seen)).upper()
    problems = []
    for name in ("booking_id", "ticket_id"):
        value = str(args.get(name) or "").strip().upper()
        if value and value not in known_text:
            problems.append(f"{name} {value} was not given by the customer or any tool.")
    attendees = str(args.get("attendees") or "").strip()
    if attendees.isdigit() and not (tool == "check_room_availability" and attendees == "1"):
        if int(attendees) not in numbers_in(given_text) | _attendees_in(seen):
            problems.append(f"The number of people ({attendees}) was not given by the customer or any tool.")
    return problems
