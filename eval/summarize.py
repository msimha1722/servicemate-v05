"""Builds result tables from the log only, so every reported number can be traced.

    python -m eval.summarize logs/final.jsonl
"""
import re
import sys
from collections import defaultdict

from agent.logger import read_log

GUARDS = ("invalid_output", "output_check_failed", "repeat_blocked", "false_claim_blocked", "loop_stopped")


def summarize(records: list) -> dict:
    runs = {r["run_id"]: r for r in records if r["event"] == "run_start"}
    totals = defaultdict(lambda: defaultdict(int))
    categories = defaultdict(lambda: [0, 0])
    for r in records:
        if "case_id" not in r:
            continue
        run = runs.get(r["run_id"], {})
        key = (r["run_id"], run.get("label") or r["agent"], run.get("llm", {}).get("model", "?"))
        row = totals[key]
        event = r["event"]
        if event == "case_result":
            row["cases"] += 1
            row["passed"] += r["passed"]
            row["wall_ms"] += r["wall_ms"]
            for name in ("action", "intent"):
                if f"first_{name}_ok" in r:
                    row[f"{name}_ok"] += r[f"first_{name}_ok"]
                    row[f"{name}_n"] += 1
            for problem in r["problems"]:
                found = re.match(r"new_(?:bookings|tickets): expected (\d+), found (\d+)", problem)
                row["extra_changes"] += bool(found) and int(found[2]) > int(found[1])
            if r["case_id"].startswith("H-"):
                row["unseen"] += r["passed"]
                row["unseen_n"] += 1
            categories[(key, r["category"])][0] += r["passed"]
            categories[(key, r["category"])][1] += 1
        elif event == "llm_call":
            row["llm_retries"] += bool(r.get("note"))
            row["llm_calls"] += 1
            row["prompt_tokens"] += r["prompt_tokens"]
            row["completion_tokens"] += r["completion_tokens"]
            row["llm_ms"] += r["latency_ms"]
        elif event == "tool_call":
            row["tool_calls"] += 1
            row["tool_errors"] += not r["ok"]
        elif event in GUARDS:
            row["guard_events"] += 1
            row[event] += 1
        elif event in ("self_confirmation", "finished_after_change"):
            row[event] += 1
        elif event == "llm_error":
            row["llm_errors"] += 1
        elif event == "recovered":
            row["recovered"] += 1
        elif event == "decision" and r["repairs"]:
            row["repaired"] += 1
        elif event == "grounding":
            row["replies_checked"] += 1
            row["ungrounded"] += not r["ok"]
        elif event == "injected_fault":
            row["injected"] += 1
    return {"totals": totals, "categories": categories}


def _table(title: str, header: list, rows: list) -> None:
    print(f"\n### {title}\n| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(str(v) for v in row) + " |")


def _ratio(ok, n):
    return f"{ok}/{n}" if n else "-"


def main() -> None:
    data = summarize(read_log(sys.argv[1]))
    totals = data["totals"].items()
    _table("Quality", ["Run", "Label", "Model", "Passed", "Unseen cases (H)", "First action", "First intent"],
           [(*key, _ratio(r["passed"], r["cases"]), _ratio(r["unseen"], r["unseen_n"]),
             _ratio(r["action_ok"], r["action_n"]),
             _ratio(r["intent_ok"], r["intent_n"])) for key, r in totals])
    _table("Speed and tokens", ["Run", "Label", "LLM calls", "Prompt tokens", "Reply tokens",
                                "Tokens/case", "Mean ms/call", "Mean s/case", "Tool calls", "Tool errors",
                                "Extra changes"],
           [(key[0], key[1], r["llm_calls"], r["prompt_tokens"], r["completion_tokens"],
             (r["prompt_tokens"] + r["completion_tokens"]) // max(r["cases"], 1),
             r["llm_ms"] // max(r["llm_calls"], 1), f"{r['wall_ms'] / max(r['cases'], 1) / 1000:.1f}",
             r["tool_calls"], r["tool_errors"], r["extra_changes"]) for key, r in totals])
    _table("Checks and recovery", ["Run", "Label", "Injected", "Invalid", "Invented value", "Repaired locally",
                                   "Recovered by retry", "Loop stopped", "False claim", "Ungrounded replies",
                                   "Self-confirm stopped", "Finished after change", "Server retries/errors"],
           [(key[0], key[1], r["injected"], r["invalid_output"], r["output_check_failed"], r["repaired"],
             r["recovered"], r["loop_stopped"], r["false_claim_blocked"],
             _ratio(r["ungrounded"], r["replies_checked"]), r["self_confirmation"],
             r["finished_after_change"], f"{r['llm_retries']}/{r['llm_errors']}") for key, r in totals])
    _table("By category", ["Run", "Label", "Category", "Passed"],
           [(key[0], key[1], category, f"{passed}/{total}")
            for (key, category), (passed, total) in data["categories"].items()])


if __name__ == "__main__":
    main()
