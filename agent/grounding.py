"""Own improvement: check the facts in a model's reply against tool results before showing it.

Motivation (development runs, case M1-07): the reply said a room was "not available" when the
tool had reported it was too small. The end state was right, so no other check caught it.
Checked: why a room cannot be used, room IDs that do not exist, and fee amounts.
"""
import re

UNAVAILABLE = re.compile(r"already (?:booked|taken|reserved)|(?:not|isn't|is not) (?:currently )?(?:available|free)|"
                         r"unavailable|occupied|(?:is|are) (?:booked|taken|reserved)", re.IGNORECASE)
TOO_SMALL = re.compile(r"too small|capacity|(?:only )?(?:holds?|fits?|seats?|accommodates?)|cannot hold",
                       re.IGNORECASE)
# "You have already booked R102" is about the customer's own booking, not about availability.
OWN_BOOKING = re.compile(r"\byou(?:'ve| have)? (?:already )?(?:booked|reserved)\b|\byour (?:existing )?booking\b",
                         re.IGNORECASE)
# "not available for 20 people" already says that size is the reason.
SIZE_QUALIFIED = re.compile(r"(?:not available|unavailable|not suitable) for \d+ (?:people|persons|attendees)",
                            re.IGNORECASE)
AMOUNT = re.compile(r"(?:Rs\.?|INR|₹)\s*(\d+)|(\d+)\s*rupees", re.IGNORECASE)


def room_facts(observations: list) -> dict:
    """room_id -> "booked", "too_small" or "free", as the tools reported in this task."""
    facts = {}
    for step in observations:
        seen = step["observation"]
        for room in seen.get("available_rooms", []) + seen.get("alternatives", []):
            facts[room["room_id"]] = "free"
        for room in seen.get("excluded_rooms", []):
            facts[room["room_id"]] = "too_small" if room["reason"].startswith("too small") else "booked"
        named = re.match(r"(R\d{3}) ", seen.get("message", ""))
        if named and seen.get("error") == "OVER_CAPACITY":
            facts[named[1]] = "too_small"
        elif named and seen.get("error") == "ROOM_UNAVAILABLE":
            facts[named[1]] = "booked"
    return facts


def _fees(value) -> set:
    if isinstance(value, dict):
        found = {v for k, v in value.items() if k in ("fee", "late_cancellation_fee_rs") and isinstance(v, int)}
        return found.union(*(_fees(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(*(_fees(v) for v in value))
    return set()


def check(message: str, observations: list, rooms: dict, own_rooms=()) -> list:
    """rooms is {room_id: name}; own_rooms are rooms this customer has booked, which they can truly
    be told are booked even though no tool ran for this request. Returns (kind, subject) problems."""
    facts, problems = room_facts(observations), []
    for room_id in sorted(set(re.findall(r"\bR\d{3}\b", message))):
        if room_id not in rooms:
            problems.append(("unknown_room", room_id))
    for sentence in re.split(r"(?<=[.!?])\s+|\n", message):
        for clause in re.split(r"[;,]|\bbut\b|\bwhile\b|\band\b", sentence):
            for room_id, name in rooms.items():
                if not re.search(rf"\b(?:{room_id}|{name})\b", clause, re.IGNORECASE):
                    continue
                if (OWN_BOOKING.search(clause) or SIZE_QUALIFIED.search(clause)
                        or (room_id in own_rooms and re.search(r"booked|reserved", clause, re.IGNORECASE))):
                    continue
                if UNAVAILABLE.search(clause) and not TOO_SMALL.search(sentence):
                    fact = facts.get(room_id)
                    if fact != "booked":
                        problems.append(("wrong_reason" if fact == "too_small" else "unsupported_unavailable",
                                         room_id))
                elif re.search("too small", clause, re.IGNORECASE) and facts.get(room_id) == "booked":
                    problems.append(("wrong_reason", room_id))
    allowed = set().union(*(_fees(s["observation"]) for s in observations))
    for match in AMOUNT.finditer(message):
        amount = int(match[1] or match[2])
        if amount not in allowed:
            problems.append(("unsupported_fee", str(amount)))
    return sorted(set(problems))


def correction(problems: list, observations: list, rooms: dict, capacities: dict, rule_text: str) -> str:
    """A replacement reply written by code from the same facts."""
    facts, lines = room_facts(observations), []
    for kind, subject in problems:
        if kind == "unknown_room":
            lines.append(f"There is no room {subject}. The rooms are {', '.join(rooms)}.")
        elif kind == "unsupported_fee":
            lines.append(rule_text)
        elif facts.get(subject) == "too_small":
            lines.append(f"{rooms[subject]} ({subject}) is too small: it holds {capacities[subject]} people.")
        elif facts.get(subject) == "booked":
            lines.append(f"{rooms[subject]} ({subject}) is already booked for that time.")
        else:
            lines.append(f"I have not checked whether {rooms[subject]} ({subject}) is free.")
    return " ".join(dict.fromkeys(lines)) + " How would you like to continue?"
