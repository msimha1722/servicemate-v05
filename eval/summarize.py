"""Builds result tables from the log only, so every reported number can be traced.

    python -m eval.summarize logs/final.jsonl
"""
import sys
from collections import defaultdict

from agent.logger import read_log

GUARDS = ("invalid_output", "repeat_blocked", "false_claim_blocked", "loop_stopped")


def summarize(records: list) -> dict:
    llm_info = {r["run_id"]: r["llm"]["model"] for r in records if r["event"] == "run_start"}
    totals = defaultdict(lambda: defaultdict(int))
    categories = defaultdict(lambda: [0, 0])
    for r in records:
        if "case_id" not in r:
            continue
        key = (r["run_id"], r["agent"], llm_info.get(r["run_id"], "?"))
        row = totals[key]
        event = r["event"]
        if event == "case_result":
            row["cases"] += 1
            row["passed"] += r["passed"]
            row["wall_ms"] += r["wall_ms"]
            categories[(key, r["category"])][0] += r["passed"]
            categories[(key, r["category"])][1] += 1
        elif event == "llm_call":
            row["llm_calls"] += 1
            row["prompt_tokens"] += r["prompt_tokens"]
            row["completion_tokens"] += r["completion_tokens"]
        elif event == "tool_call":
            row["tool_calls"] += 1
            row["tool_errors"] += not r["ok"]
        elif event in GUARDS:
            row["guard_events"] += 1
    return {"totals": totals, "categories": categories}


def main() -> None:
    data = summarize(read_log(sys.argv[1]))
    print("| Run | Agent | Model | Passed | LLM calls | Prompt tokens | Reply tokens | Tool calls "
          "| Tool errors | Guard events | Mean s/case |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for (run, agent, model), row in data["totals"].items():
        cases = row["cases"] or 1
        print(f"| {run} | {agent} | {model} | {row['passed']}/{row['cases']} | {row['llm_calls']} "
              f"| {row['prompt_tokens']} | {row['completion_tokens']} | {row['tool_calls']} "
              f"| {row['tool_errors']} | {row['guard_events']} | {row['wall_ms'] / cases / 1000:.1f} |")
    print("\n| Run | Agent | Category | Passed |\n|---|---|---|---|")
    for ((run, agent, _), category), (passed, total) in data["categories"].items():
        print(f"| {run} | {agent} | {category} | {passed}/{total} |")


if __name__ == "__main__":
    main()
