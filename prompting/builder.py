"""Builds the messages sent to the model.

Styles (SERVICEMATE_PROMPT), kept runnable so they can be compared:
  v1          first zero-shot prompt
  v2          improved zero-shot prompt with intent, missing details and a decision order
  v2_fewshot  v2 plus worked examples
  v3          rewritten after the first full lab run
  v4          v3 with choices written as words, not "a" | "b", and a named-room rule (default)
  v4_fewshot  v4 plus the same worked examples
"""
import json
from datetime import timedelta
from pathlib import Path

PROMPTS = Path(__file__).with_name("prompts")
STYLES = {"v1": ("system_v1.txt",), "v2": ("system_v2.txt",),
          "v2_fewshot": ("system_v2.txt", "examples.txt"),
          "v3": ("system_v3.txt",), "v3_fewshot": ("system_v3.txt", "examples.txt"),
          "v4": ("system_v4.txt",), "v4_fewshot": ("system_v4.txt", "examples.txt")}


def system_prompt(context: dict) -> str:
    style = context.get("prompt_style", "v4")
    text = "".join((PROMPTS / name).read_text(encoding="utf-8") for name in STYLES[style])
    today = context["session_date"]
    tomorrow = today + timedelta(days=1)
    # {memory} is filled last so that stored text is never treated as a placeholder.
    values = {"session_date": f"{today} ({today:%A})", "tomorrow": f"{tomorrow} ({tomorrow:%A})",
              "customer_id": context["customer_id"], "tools": context["tools"],
              "memory": context["memory"] or "none"}
    for name, value in values.items():
        text = text.replace("{" + name + "}", value)
    return text


def observation_messages(observations: list) -> list:
    messages = []
    for step in observations:
        if step["decision"]:
            messages.append({"role": "assistant", "content": step["decision"]})
        messages.append({"role": "user", "content": "Observation: " + json.dumps(step["observation"])})
    return messages


def build_messages(context: dict) -> list:
    return [{"role": "system", "content": system_prompt(context)}, *context["history"],
            {"role": "user", "content": context["user_message"]},
            *observation_messages(context["observations"])]
