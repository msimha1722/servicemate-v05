"""Finds preference statements and memory commands with fixed patterns.

Chosen over asking the model to extract facts: it costs no tokens, cannot invent a fact and
gives the same result on every run. The price is that unusual phrasings are missed.
"""
import re

from db.seed import ROOMS

ROOM_NAMES = {name.lower(): f"{room_id} ({name})" for room_id, name, *_ in ROOMS}
ROOM_NAMES.update({room_id.lower(): f"{room_id} ({name})" for room_id, name, *_ in ROOMS})
_ROOM = "(" + "|".join(ROOM_NAMES) + ")"
_NUMBER = r"(\d{1,2}|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
_WORDS = {word: str(i) for i, word in enumerate(
    "two three four five six seven eight nine ten eleven twelve".split(), start=2)}

PATTERNS = [(key, re.compile(pattern, re.IGNORECASE)) for key, pattern in (
    ("preferred_room", r"\b(?:i (?:now )?(?:prefer|like)|i (?:usually|always) (?:book|use|take)|"
                       rf"my (?:preferred|favou?rite|usual) room is(?: now)?) (?:the )?(?:room )?{_ROOM}(?: room)?"),
    ("team_size", rf"\bmy team(?: size)?(?: now)? (?:has|is)(?: now)? {_NUMBER}(?: people| members)?"),
    ("preferred_time", r"\bi (?:now )?(?:prefer|like|usually (?:meet|book)) (?:to meet )?(?:in the )?"
                       r"(mornings?|afternoons?|evenings?)(?: meetings| slots)?"),
    ("equipment", r"\bi (?:usually|always) need (?:a |an |the )?"
                  r"(projector|whiteboard|video conference|microphone)"),
)]
# Only an instruction to remember counts, not "I do not remember ..." or "do you remember ...?".
NOTE = re.compile(r"(?:^\s*|[.!?,;]\s*|\b(?:please|and|also|can you|could you) )remember (?:that )?"
                  r"(?!(?:me|what|when|which|who|how|if|about)\b)([^.!?]{4,120})", re.IGNORECASE)

LABELS = {"preferred_room": "preferred room", "team_size": "team size",
          "preferred_time": "preferred time", "equipment": "equipment", "note": "note"}

_FILLER = {"please", "remember", "that", "and", "also", "from", "now", "on", "actually", "in", "future",
           "hi", "hello", "fyi", "just", "so", "you", "know"}


def label(key: str) -> str:
    return LABELS[key.split(":")[0]]


def preferences(message: str) -> list:
    """[(key, value), ...] stated in the message."""
    found = []
    for key, pattern in PATTERNS:
        match = pattern.search(message)
        if not match:
            continue
        value = match[1].lower()
        if key == "preferred_room":
            value = ROOM_NAMES[value]
        elif key == "team_size":
            value = _WORDS.get(value, value)
        elif key == "preferred_time":
            value = value.rstrip("s")
        found.append((key, value))
    if not found:
        match = NOTE.search(message)
        if match:
            value = match[1].strip()
            found.append(("note:" + value.lower(), value))
    return found


def is_statement(message: str) -> bool:
    """True when the message only states preferences, so no model call is needed."""
    rest = message
    for _, pattern in PATTERNS:
        rest = pattern.sub(" ", rest)
    rest = NOTE.sub(" ", rest)
    return len([w for w in re.findall(r"[a-z0-9]+", rest.lower()) if w not in _FILLER]) <= 1


SHOW = re.compile(r"(?:what (?:all )?do you (?:remember|know|have|store) (?:about|on) me|"
                  r"what have you (?:saved|stored) about me|show (?:me )?my (?:memory|saved data))[ ?.!]*",
                  re.IGNORECASE)
FORGET = re.compile(r"(?:please )?(forget|delete|remove) (my .+?|everything.*?|all .+?|that i .+?|"
                    r"what you know.*?)[ .!]*", re.IGNORECASE)

TARGETS = (("all", r"everything(?: you (?:know|remember))?|all (?:about me|my data|of it)|"
                   r"what you (?:know|remember)|my (?:data|memory)"),
           ("preferred_room", r"(?:preferred|favou?rite|usual) room|room preference"),
           ("team_size", r"team size"),
           ("preferred_time", r"(?:preferred|usual) time|time preference|meeting time preference"),
           ("equipment", r"equipment(?: preference)?"),
           ("episodes", r"history|past (?:requests|bookings)"),
           ("note", r"notes?"))
_TAIL = r"(?: please| from (?:your )?memory| about me)*"


def forget_target(message: str):
    """None if the message is not a forget request, else a key, 'all', 'episodes' or free text."""
    match = FORGET.fullmatch(message.strip().rstrip(".! "))
    if not match:
        return None
    verb, wanted = match[1].lower(), match[2].lower()
    for target, pattern in TARGETS:
        if re.fullmatch(rf"(?:my )?(?:{pattern}){_TAIL}", wanted):
            return target
    # "remove my team meeting" is about the booking system, not about memory.
    if verb != "forget" or re.search(r"\b(?:booking|ticket|reservation|meeting|slot|[bt]\d{4})s?\b", wanted):
        return None
    return wanted
