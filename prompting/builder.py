"""PLACEHOLDER for Member 2: builds the messages sent to the model."""
import json
from pathlib import Path

SYSTEM_PROMPT = Path(__file__).with_name("system_prompt.txt").read_text(encoding="utf-8")


def build_messages(context: dict) -> list:
    system = SYSTEM_PROMPT.format(
        session_date=f"{context['session_date']} ({context['session_date']:%A})",
        customer_id=context["customer_id"],
        tools=context["tools"],
        memory=context["memory"] or "none",
    )
    messages = [{"role": "system", "content": system}, *context["history"],
                {"role": "user", "content": context["user_message"]}]
    for step in context["observations"]:
        if step["decision"]:
            messages.append({"role": "assistant", "content": step["decision"]})
        messages.append({"role": "user",
                         "content": "Observation: " + json.dumps(step["observation"])})
    return messages
