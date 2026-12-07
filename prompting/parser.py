"""Format check for model output, with free local repairs before asking the model again."""
import json
import re
from dataclasses import dataclass, field

ACTIONS = ("tool", "ask_user", "final", "refuse")
INTENTS = ("availability", "book", "move", "cancel", "list_bookings", "ticket", "ticket_status",
           "rules", "out_of_scope", "other")


class ParseError(Exception):
    pass


@dataclass
class TurnResult:
    thought: str
    action: str
    tool: str = ""
    args: dict = field(default_factory=dict)
    message: str = ""
    intent: str = "other"
    missing: list = field(default_factory=list)
    repairs: list = field(default_factory=list)


def _load(raw: str, repairs: list):
    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        first = error
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        body = raw[start:end + 1]
        for name, text in (("extracted_json", body),
                           ("removed_trailing_comma", re.sub(r",\s*([}\]])", r"\1", body))):
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            repairs.append(name)
            return data
    raise ParseError(f"Reply was not valid JSON: {first.msg}.")


def parse(raw: str, tool_names=()) -> TurnResult:
    repairs = []
    data = _load(raw, repairs)
    if not isinstance(data, dict):
        raise ParseError("Reply must be one JSON object.")
    action, tool = data.get("action"), data.get("tool")
    if action in tool_names:  # a common slip: the tool name written as the action
        action, tool = "tool", action
        repairs.append("tool_name_as_action")
    if action not in ACTIONS:
        raise ParseError(f"'action' must be one of: {', '.join(ACTIONS)}.")
    args, message = data.get("args") or {}, data.get("message") or ""
    if action == "tool" and not (isinstance(tool, str) and tool and isinstance(args, dict)):
        raise ParseError("A tool action needs a 'tool' name and an 'args' object.")
    if action != "tool" and not (isinstance(message, str) and message.strip()):
        raise ParseError(f"A '{action}' action needs a non-empty 'message'.")
    intent = data.get("intent")
    missing = data.get("missing")
    return TurnResult(
        thought=str(data.get("thought", "")), action=action,
        tool=tool if action == "tool" else "", args=args if action == "tool" else {},
        message=str(message), intent=intent if intent in INTENTS else "other",
        missing=[str(item) for item in missing] if isinstance(missing, list) else [],
        repairs=repairs)
