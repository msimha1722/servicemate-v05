"""PLACEHOLDER for Member 2: checks model output before the application uses it."""
import json
from dataclasses import dataclass, field

ACTIONS = ("tool", "ask_user", "final", "refuse")


class ParseError(Exception):
    pass


@dataclass
class TurnResult:
    thought: str
    action: str
    tool: str = ""
    args: dict = field(default_factory=dict)
    message: str = ""


def parse(raw: str) -> TurnResult:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ParseError(f"Reply was not valid JSON: {error.msg}.") from error
    if not isinstance(data, dict) or data.get("action") not in ACTIONS:
        raise ParseError(f"'action' must be one of: {', '.join(ACTIONS)}.")
    action = data["action"]
    tool, args, message = data.get("tool"), data.get("args") or {}, data.get("message") or ""
    if action == "tool" and not (isinstance(tool, str) and tool and isinstance(args, dict)):
        raise ParseError("A tool action needs a 'tool' name and an 'args' object.")
    if action != "tool" and not (isinstance(message, str) and message.strip()):
        raise ParseError(f"A '{action}' action needs a non-empty 'message'.")
    return TurnResult(str(data.get("thought", "")), action, tool if action == "tool" else "",
                      args if action == "tool" else {}, str(message))
