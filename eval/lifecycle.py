"""Task 1(d): prints the agent lifecycle of one conversation from the log, with tokens per step.

    python -m eval.lifecycle logs/dev.jsonl              (lists conversations)
    python -m eval.lifecycle logs/dev.jsonl <conversation_id>
"""
import sys

from agent.logger import read_log


def describe(r: dict) -> str:
    event = r["event"]
    if event == "user_message":
        return f"UNDERSTAND  user: {r['text']}"
    if event == "route":
        return f"PLAN        route: {r['kind']}"
    if event == "llm_call":
        return (f"PLAN        step {r['step']} [prompt {r['prompt_tokens']}, reply "
                f"{r['completion_tokens']} tokens, {r['latency_ms']} ms]\n            {r['output'].strip()}")
    if event == "tool_check":
        return f"ACT (check) {r['tool']} {r['args']} -> {r.get('summary') or r.get('message')}"
    if event == "confirmation":
        return f"ACT         customer answered: {r['decision']}"
    if event == "tool_call":
        outcome = r["result"] if r["ok"] else f"{r['error']}: {r['message']}"
        return f"ACT         {r['tool']} {r['args']}\nOBSERVE     {outcome}"
    if event == "reply":
        return f"RESPOND     {r['text']}"
    if event in ("invalid_output", "repeat_blocked", "false_claim_blocked", "loop_stopped", "llm_error"):
        return f"GUARD       {event}: {r.get('reason') or r.get('error') or r.get('claimed') or ''}"
    return ""


def main() -> None:
    records = read_log(sys.argv[1])
    if len(sys.argv) < 3:
        seen = {}
        for r in records:
            if r["event"] == "user_message":
                seen.setdefault(r["conversation_id"], r.get("case_id", "") + " " + r["text"])
        for conversation, first in seen.items():
            print(conversation, first)
        return
    prompt = reply = 0
    for r in records:
        if r.get("conversation_id") != sys.argv[2]:
            continue
        line = describe(r)
        if line:
            print(line)
        if r["event"] == "llm_call":
            prompt += r["prompt_tokens"]
            reply += r["completion_tokens"]
    print(f"\nTotal tokens: prompt {prompt}, reply {reply}")


if __name__ == "__main__":
    main()
