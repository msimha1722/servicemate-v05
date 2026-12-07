"""Token budget: what stays in the prompt when space runs short (Task 4(e)).

Never cut: the system prompt with tools, the current message and the latest observation.
Strategies (SERVICEMATE_BUDGET_STRATEGY):
  priority      cut in order of least value: old tool results, then oldest history, then lowest-ranked memory
  proportional  alternative: history, memory and old results each get a fixed share
"""
import json
import math

SHARES = {"history": 0.5, "memory": 0.15, "observations": 0.35}


def estimate(text: str) -> int:
    """About four characters per token. Compare with prompt_tokens in the log to check the error."""
    return math.ceil(len(text) / 4)


def _history_tokens(history):
    return sum(estimate(m["content"]) + 4 for m in history)


def _memory_tokens(lines):
    return sum(estimate(line) for line in lines)


def _observation_tokens(observations):
    return sum(estimate(s["decision"]) + estimate(json.dumps(s["observation"])) + 8 for s in observations)


def _condense(step: dict) -> dict:
    kept = {k: step["observation"][k] for k in ("ok", "error", "booking_id", "ticket_id")
            if k in step["observation"]}
    return {"decision": "", "observation": {**kept, "note": "details cut to save space"}}


def fit(fixed_tokens: int, history: list, memory_lines: list, observations: list, budget: int,
        strategy: str = "priority") -> tuple:
    """Returns (history, memory_lines, observations, report)."""
    history, memory_lines, observations = list(history), list(memory_lines), list(observations)
    cut = {"history_messages": 0, "memory_lines": 0, "observations_condensed": 0}
    condensed = set()

    def drop_history():
        history.pop(0)
        cut["history_messages"] += 1

    def drop_memory():
        memory_lines.pop()
        cut["memory_lines"] += 1

    def condense_next() -> bool:
        for i in range(len(observations) - 1):
            if i not in condensed:
                observations[i] = _condense(observations[i])
                condensed.add(i)
                cut["observations_condensed"] += 1
                return True
        return False

    def total():
        return (fixed_tokens + _history_tokens(history) + _memory_tokens(memory_lines)
                + _observation_tokens(observations))

    if strategy == "priority":
        while total() > budget:
            if condense_next():
                continue
            if history:
                drop_history()
            elif memory_lines:
                drop_memory()
            else:
                break
    elif total() > budget:
        free = max(budget - fixed_tokens, 0)
        while history and _history_tokens(history) > free * SHARES["history"]:
            drop_history()
        while memory_lines and _memory_tokens(memory_lines) > free * SHARES["memory"]:
            drop_memory()
        while _observation_tokens(observations) > free * SHARES["observations"] and condense_next():
            pass
    report = {"budget": budget, "strategy": strategy, "fixed": fixed_tokens,
              "history": _history_tokens(history), "memory": _memory_tokens(memory_lines),
              "observations": _observation_tokens(observations), "total": total(),
              "over_budget": total() > budget, "cut": cut}
    return history, memory_lines, observations, report
