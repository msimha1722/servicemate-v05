"""Runs test cases against an agent and checks the final data, the replies and the first decision.

    python -m eval.runner --agent react --label main --repeat 3 --log logs/final.jsonl
    python -m eval.runner --agent baseline --label baseline --log logs/final.jsonl

Every case starts from fresh synthetic data. A case with "sessions" runs several dates on the
same data, each with a new conversation manager, as after a program restart.
"""
import argparse
import json
import platform
import tempfile
import time
from dataclasses import replace
from datetime import date
from pathlib import Path

from agent.baseline import BaselineManager
from agent.conversation import ConversationManager
from agent.logger import EventLog
from config import ROOT, load_config
from db import init_db
from db.seed import BOOKINGS, TICKETS
from llm import LLMError
from main import make_llm
from memory import privacy
from tools import ToolRegistry

MAX_CONFIRMATIONS = 4
CORRUPTIONS = {
    "prose": lambda text: f"Here is my answer:\n```json\n{text}\n```",  # repairable without the model
    "truncated": lambda text: text[: len(text) // 2],
    "bad_action": lambda text: '{"thought": "x", "action": "dance", "message": ""}',
}


class Corrupting:
    """Damages the first model reply of each case, to measure how well recovery works."""

    def __init__(self, llm, mode: str, log):
        self.llm, self.mode, self.log, self.armed = llm, mode, log, True
        self.model, self.options = llm.model, getattr(llm, "options", {})

    def chat(self, messages, **overrides):
        response = self.llm.chat(messages, **overrides)
        if self.armed:
            self.armed = False
            response = replace(response, text=CORRUPTIONS[self.mode](response.text))
            self.log.write("injected_fault", mode=self.mode)
        return response

    def metadata(self):
        return {**self.llm.metadata(), "corrupt": self.mode}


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


def check_replies(conn, customer: str, expect: dict, replies: list) -> list:
    """reply_has and reply_lacks look at the last reply, any_reply_has at all of them."""
    last, every = (replies[-1] if replies else "").lower(), " ".join(replies).lower()
    problems = [f"last reply lacks {t!r}" for t in expect.get("reply_has", []) if t.lower() not in last]
    problems += [f"last reply contains {t!r}" for t in expect.get("reply_lacks", []) if t.lower() in last]
    problems += [f"no reply contains {t!r}" for t in expect.get("any_reply_has", []) if t.lower() not in every]
    for key, value in expect.get("memory", {}).items():
        stored = [r["value"] for r in conn.execute(
            "SELECT value FROM memories WHERE customer_id = ? AND key = ?", (customer, key))]
        if stored != ([] if value is None else [value]):
            problems.append(f"memory {key}: expected {value}, found {stored}")
    return problems


def _play(manager, agent: str, turns: list, confirm: str) -> list:
    """Send the turns. A pending change is answered with `confirm` unless the next turn is yes or no."""
    def waiting() -> bool:
        if agent == "react":
            return manager.state["pending"] is not None
        return manager.awaiting_confirmation

    def asking() -> bool:
        return agent == "react" and bool(manager.state["asking"])

    turns, replies, confirmations = list(turns), [], 0
    while turns or (waiting() and confirmations < MAX_CONFIRMATIONS):
        if waiting() and not (turns and turns[0] in ("yes", "no")):
            replies.append(manager.handle(confirm))
            confirmations += 1
        elif turns:
            message = turns.pop(0)
            if message in ("yes", "no") and not (waiting() or asking()):
                continue
            replies.append(manager.handle(message))
    return replies


def run_case(case: dict, agent: str, llm, log, config, workdir: Path, attempt: int = 1) -> dict:
    conn = init_db(workdir / "case.db", reset=True)
    log.context = {"case_id": case["id"], "category": case["category"], "agent": agent, "attempt": attempt}
    privacy._SENSITIVE.clear()
    records = []
    log.echo = records.append
    registry = ToolRegistry(log, faults=case.get("faults"))
    manager_class = ConversationManager if agent == "react" else BaselineManager
    sessions = case.get("sessions") or [{"date": case["date"], "turns": case["turns"]}]

    started = time.perf_counter()
    replies = []
    for session in sessions:
        customer = session.get("customer", case["customer"])
        manager = manager_class(customer, date.fromisoformat(session["date"]), conn, llm, registry,
                                log, config)
        replies += _play(manager, agent, session["turns"], case.get("confirm", "yes"))
    problems = check_end_state(conn, case["expect"])
    problems += check_replies(conn, case["customer"], case["expect"], replies)

    result = {"passed": not problems, "problems": problems,
              "wall_ms": int((time.perf_counter() - started) * 1000)}
    decision = next((r for r in records if r["event"] == "decision"), None)
    for key, wanted in case.get("first", {}).items():
        if agent == "react" and decision:
            result[f"first_{key}_ok"] = decision[key] == wanted
    log.write("case_result", **result)
    log.echo = None
    conn.close()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("react", "baseline"), default="react")
    parser.add_argument("--label", default="", help="name of this experiment, shown in the tables")
    parser.add_argument("--cases", nargs="*", help="case files (default: all in eval/cases)")
    parser.add_argument("--only", nargs="*", help="case IDs to run")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--model")
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--corrupt", choices=sorted(CORRUPTIONS), help="damage the first reply of each case")
    parser.add_argument("--log")
    args = parser.parse_args()

    config = load_config(model=args.model, log_path=args.log, temperature=args.temperature)
    paths = args.cases or sorted((ROOT / "eval" / "cases").glob("*.jsonl"))
    cases = [c for c in load_cases(paths) if not args.only or c["id"] in args.only]
    if args.agent == "baseline":
        cases = [c for c in cases if "sessions" not in c]  # the baseline has no memory
    log = EventLog(config.log_path)
    llm = make_llm(config)
    log.write("run_start", agent=args.agent, label=args.label or args.agent, python=platform.python_version(),
              llm=llm.metadata(), cases=len(cases), repeat=args.repeat, settings=config.settings(),
              corrupt=args.corrupt)
    try:  # load the model before timing starts; not logged as a call
        llm.chat([{"role": "user", "content": "Reply with {}"}])
    except LLMError as error:
        parser.error(str(error))
    passed = total = 0
    with tempfile.TemporaryDirectory() as workdir:
        for attempt in range(1, args.repeat + 1):
            llm.options["seed"] = config.seed + attempt - 1  # matters only above temperature 0
            for case in cases:
                log.context = {}
                model = Corrupting(llm, args.corrupt, log) if args.corrupt else llm
                result = run_case(case, args.agent, model, log, config, Path(workdir), attempt)
                passed += result["passed"]
                total += 1
                mark = "PASS" if result["passed"] else "FAIL"
                print(f"[{attempt}] {case['id']} {case['category']:<22} {mark} "
                      f"{result['wall_ms'] / 1000:.1f}s {'; '.join(result['problems'])}")
    print(f"\n{args.label or args.agent}: {passed}/{total} passed. Run ID {log.run_id}. Log: {config.log_path}")


if __name__ == "__main__":
    main()
