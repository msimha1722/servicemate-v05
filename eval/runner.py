"""Runs test cases against an agent and checks the final state of the database.

    python -m eval.runner --agent react --repeat 3 --log logs/final.jsonl
    python -m eval.runner --agent baseline --repeat 3 --log logs/final.jsonl

Member 4 owns and extends this runner. Every case starts from fresh synthetic data.
"""
import argparse
import json
import platform
import tempfile
import time
from datetime import date
from pathlib import Path

from agent.baseline import BaselineManager
from agent.conversation import ConversationManager
from agent.logger import EventLog
from config import ROOT, load_config
from db import init_db
from db.seed import BOOKINGS, TICKETS
from main import make_llm
from tools import ToolRegistry

MAX_CONFIRMATIONS = 4


def load_cases(paths: list) -> list:
    cases = []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            cases += [json.loads(line) for line in handle if line.strip()]
    return cases


def _exists(conn, spec: dict) -> bool:
    where = " AND ".join(f"{column} = ?" for column in spec["match"])
    query = f"SELECT 1 FROM {spec['table']} WHERE {where}"
    return conn.execute(query, list(spec["match"].values())).fetchone() is not None


def check_end_state(conn, expect: dict) -> list:
    problems = [f"missing row {s}" for s in expect.get("rows", []) if not _exists(conn, s)]
    problems += [f"forbidden row {s}" for s in expect.get("forbid", []) if _exists(conn, s)]
    for key, table, column, seeded in (("new_bookings", "bookings", "booking_id", BOOKINGS),
                                       ("new_tickets", "tickets", "ticket_id", TICKETS)):
        if key in expect:
            old = {row[0] for row in seeded}
            new = [r for r in conn.execute(f"SELECT {column} FROM {table}") if r[0] not in old]
            if len(new) != expect[key]:
                problems.append(f"{key}: expected {expect[key]}, found {len(new)}")
    return problems


def run_case(case: dict, agent: str, llm, log, config, workdir: Path) -> dict:
    conn = init_db(workdir / "case.db", reset=True)
    log.context = {"case_id": case["id"], "category": case["category"], "agent": agent}
    registry = ToolRegistry(log, faults=case.get("faults"))
    manager_class = ConversationManager if agent == "react" else BaselineManager
    manager = manager_class(case["customer"], date.fromisoformat(case["date"]), conn, llm,
                            registry, log, config)

    def waiting() -> bool:
        if agent == "react":
            return manager.state["pending"] is not None
        return manager.awaiting_confirmation

    started = time.perf_counter()
    turns = list(case["turns"])
    confirmations = 0
    while turns or (waiting() and confirmations < MAX_CONFIRMATIONS):
        # Scripted turns come first; a plain "yes" turn answers a pending confirmation.
        if waiting() and not (turns and turns[0] in ("yes", "no")):
            manager.handle(case.get("confirm", "yes"))
            confirmations += 1
        elif turns:
            message = turns.pop(0)
            if message in ("yes", "no") and not waiting():
                continue
            manager.handle(message)
    problems = check_end_state(conn, case["expect"])
    result = {"passed": not problems, "problems": problems,
              "wall_ms": int((time.perf_counter() - started) * 1000)}
    log.write("case_result", **result)
    conn.close()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("react", "baseline"), default="react")
    parser.add_argument("--cases", nargs="*", help="case files (default: all in eval/cases)")
    parser.add_argument("--only", nargs="*", help="case IDs to run")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--model")
    parser.add_argument("--log")
    args = parser.parse_args()

    config = load_config(model=args.model, log_path=args.log)
    paths = args.cases or sorted((ROOT / "eval" / "cases").glob("*.jsonl"))
    cases = [c for c in load_cases(paths) if not args.only or c["id"] in args.only]
    log = EventLog(config.log_path)
    llm = make_llm(config)
    log.write("run_start", agent=args.agent, python=platform.python_version(), llm=llm.metadata(),
              cases=len(cases), repeat=args.repeat, settings=config.settings())
    passed = total = 0
    with tempfile.TemporaryDirectory() as workdir:
        for attempt in range(1, args.repeat + 1):
            for case in cases:
                log.context = {}
                result = run_case(case, args.agent, llm, log, config, Path(workdir))
                passed += result["passed"]
                total += 1
                mark = "PASS" if result["passed"] else "FAIL"
                print(f"[{attempt}] {case['id']} {case['category']:<22} {mark} "
                      f"{result['wall_ms'] / 1000:.1f}s {'; '.join(result['problems'])}")
    print(f"\n{args.agent}: {passed}/{total} passed. Run ID {log.run_id}. Log: {config.log_path}")


if __name__ == "__main__":
    main()
