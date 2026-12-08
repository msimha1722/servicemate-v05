"""Format check for model output, with free local repairs before asking the model again."""
import json
import re
from dataclasses import dataclass, field

ACTIONS = ("tool", "ask_user", "final", "refuse")
# The model asking for a yes or no itself. The application does that, from checked values.
SELF_CONFIRM = re.compile(r"\bconfirm\b|are you sure|is that correct|shall i\b|should i\b|would you like me to",
                          re.IGNORECASE)
INTENTS = ("availability", "book", "move", "cancel", "list_bookings", "ticket", "ticket_status",
           "rules", "out_of_scope", "other")


# '"intent": "cancel" | "ticket"' copied from a list of choices: keep the first.
UNION = re.compile(r'("(?:intent|action)"\s*:\s*"[^"]*")(?:\s*\|\s*"[^"]*")+')


class ParseError(Exception):
    def __init__(self, message, empty_final=False):
        super().__init__(message)
        self.empty_final = empty_final  # the model said "final" but wrote nothing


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
        no_comma = re.sub(r",\s*([}\]])", r"\1", body)
        for name, text in (("extracted_json", body), ("removed_trailing_comma", no_comma),
                           ("kept_first_choice", UNION.sub(r"\1", no_comma))):
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            repairs.append(name)
            return data
    raise ParseError(f"Reply was not valid JSON: {first.msg}.")


def _reply_action(intent, text: str) -> str:
    if text.rstrip().endswith("?") or intent == "ask_user":
        return "ask_user"
    return "refuse" if intent in ("out_of_scope", "refuse") else "final"


def parse(raw: str, tool_names=(), no_argument_tools=()) -> TurnResult:
    repairs = []
    data = _load(raw, repairs)
    if not isinstance(data, dict):
        raise ParseError("Reply must be one JSON object.")
    action, tool = data.get("action"), data.get("tool")
    if action in tool_names:  # a common slip: the tool name written as the action
        action, tool = "tool", action
        repairs.append("tool_name_as_action")
    args, message = data.get("args") or {}, data.get("message") or ""
    text = message if isinstance(message, str) else ""
    callable_now = tool in tool_names and isinstance(args, dict) and (args or tool in no_argument_tools)
    if action is None and (callable_now or text.strip()):
        action = "tool" if callable_now else _reply_action(data.get("intent"), text)
        repairs.append("missing_action")
    elif action == "tool" and tool in (None, "", "null") and not args and text.strip():
        # A reply marked as a tool action: there is no tool to run, only text for the customer.
        action = _reply_action(data.get("intent"), text)
        repairs.append("reply_marked_as_tool")
    elif action in ("ask_user", "final") and callable_now and (not text.strip() or SELF_CONFIRM.search(text)):
        # A tool call written as a reply. Safe to run: a change still needs the customer's yes.
        action = "tool"
        repairs.append("tool_call_marked_as_reply")
    if action not in ACTIONS:
        raise ParseError(f"'action' must be one of: {', '.join(ACTIONS)}.")
    if action == "tool" and not (isinstance(tool, str) and tool and isinstance(args, dict)):
        raise ParseError("A tool action needs a 'tool' name and an 'args' object.")
    if action != "tool" and not (isinstance(message, str) and message.strip()):
        raise ParseError(f"A '{action}' action needs a non-empty 'message'.", empty_final=action == "final")
    intent = data.get("intent")
    missing = data.get("missing")
    return TurnResult(
        thought=str(data.get("thought", "")), action=action,
        tool=tool if action == "tool" else "", args=args if action == "tool" else {},
        message=str(message), intent=intent if intent in INTENTS else "other",
        missing=[str(item) for item in missing] if isinstance(missing, list) else [],
        repairs=repairs)
