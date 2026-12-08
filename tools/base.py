"""Tool definitions and input validation."""
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Callable, Optional

from db.seed import ROOMS

ROOM_NAMES = {name.lower(): room_id for room_id, name, *_ in ROOMS}


def room_id_of(text: str) -> str:
    """"R301 Cedar", "Cedar (R301)" or "Cedar" -> R301. Anything unclear is returned unchanged."""
    found = set()
    for word in re.findall(r"[A-Za-z]+\d*", str(text)):
        if re.fullmatch(r"R\d{3}", word.upper()):
            found.add(word.upper())
        elif word.lower() in ROOM_NAMES:
            found.add(ROOM_NAMES[word.lower()])
        elif word.lower() != "room":
            return text
    return found.pop() if len(found) == 1 else text


class ToolError(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False, data: dict = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.data = data or {}


@dataclass
class ToolResult:
    ok: bool
    data: dict = field(default_factory=dict)
    error_code: Optional[str] = None
    message: str = ""
    retryable: bool = False
    replayed: bool = False

    def as_observation(self) -> dict:
        if self.ok:
            return {"ok": True, **self.data}
        return {"ok": False, "error": self.error_code, "message": self.message, **self.data}


@dataclass(frozen=True)
class Param:
    kind: str  # text, integer, date, time, room_id, booking_id, ticket_id
    description: str
    required: bool = True
    choices: tuple = ()


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    params: dict
    run: Callable
    writes: bool = False
    # For tools that change data: check() validates without changing anything,
    # summarize() writes the confirmation question from checked values.
    check: Optional[Callable] = None
    summarize: Optional[Callable] = None


@dataclass
class ToolContext:
    conn: sqlite3.Connection
    customer_id: str  # set by the application, never taken from the model
    session_date: date


ID_PATTERNS = {"room_id": r"R\d{3}", "booking_id": r"B\d{4}", "ticket_id": r"T\d{4}"}


def validate_args(tool: Tool, args: dict) -> dict:
    if not isinstance(args, dict):
        raise ToolError("INVALID_ARGUMENT", "Arguments must be a JSON object.")
    unknown = sorted(set(args) - set(tool.params))
    if unknown:
        raise ToolError("INVALID_ARGUMENT", f"Unknown argument(s) for {tool.name}: {', '.join(unknown)}.")
    clean, missing = {}, []
    for name, param in tool.params.items():
        value = args.get(name)
        if value is None or (isinstance(value, str) and not value.strip()):
            if param.required:
                missing.append(name)
            continue
        clean[name] = _convert(name, param, value)
    if missing:
        raise ToolError(
            "MISSING_ARGUMENT",
            f"Missing required detail(s): {', '.join(missing)}.",
            data={"missing": missing},
        )
    return clean


def _convert(name: str, param: Param, value):
    def invalid(expected: str):
        return ToolError("INVALID_ARGUMENT", f"{name} must be {expected}, got {value!r}.")

    if param.kind == "integer":
        if isinstance(value, bool) or not re.fullmatch(r"\s*\d+\s*", str(value)) or int(value) < 1:
            raise invalid("a positive whole number")
        return int(value)
    if not isinstance(value, str):
        raise invalid("text")
    text = value.strip()
    if param.kind == "room_id":
        text = room_id_of(text)
    if param.kind == "date":
        try:
            return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
        except ValueError:
            raise invalid("a date written YYYY-MM-DD") from None
    if param.kind == "time":
        match = re.fullmatch(r"(\d{1,2}):(\d{2})", text)
        if not match or int(match[1]) > 23 or int(match[2]) > 59:
            raise invalid("a 24-hour time written HH:MM")
        return f"{int(match[1]):02d}:{match[2]}"
    if param.kind in ID_PATTERNS:
        if not re.fullmatch(ID_PATTERNS[param.kind], text.upper()):
            raise invalid(f"an ID like {ID_PATTERNS[param.kind]}")
        return text.upper()
    if param.choices:
        if text.lower() not in param.choices:
            raise invalid("one of " + ", ".join(param.choices))
        return text.lower()
    if len(text) > 300:
        raise invalid("at most 300 characters")
    return text
