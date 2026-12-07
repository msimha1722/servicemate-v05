"""Memory comparisons for Task 4(b), 4(c) and 4(e). Results are printed and written to the log.

    python -m eval.experiments --log logs/final.jsonl            (asks the model the probe questions)
    python -m eval.experiments --offline                         (no model: only what is kept)

"Kept" means the fact is still in the text sent to the model. "Answered" means the model,
given only that text, replied with it.
"""
import argparse
import platform
import tempfile
from datetime import date
from pathlib import Path

from agent.logger import EventLog
from config import load_config
from db import init_db
from llm import LLMError
from main import make_llm
from memory import LongTermMemory, budget, shortterm

SESSION = [  # one fixed first session
    ("I need a room on 2026-12-16 for the quarterly review.", "What time, and how many people?"),
    ("From 14:00 to 15:00, for 7 people.", "Done: booking B1005 is confirmed for R102 on 2026-12-16 14:00-15:00."),
    ("The projector in R201 is flickering too.", "Done: ticket T2003 is open for R201."),
    ("What are the booking hours?", "Rooms can be booked between 08:00 and 20:00."),
    ("Is Cedar free on 2026-12-17 from 09:00 to 10:00?", "Yes, Cedar is free then."),
    ("Thanks, that is useful to know.", "You are welcome. Anything else?"),
]
PROBES = {  # question, expected text
    "purpose": ("What is the meeting for?", "quarterly review"),
    "date": ("On which date is the meeting I booked?", "2026-12-16"),
    "attendees": ("For how many people did I book?", "7"),
    "booking": ("What is my booking ID?", "B1005"),
    "ticket": ("What is my ticket ID?", "T2003"),
}
PROBE_SYSTEM = ('Answer only from the conversation and notes. Reply as JSON {"answer": "..."}. '
                'Use "unknown" if it is not there.')


def ask(llm, log, context: list, question: str, expected: str):
    messages = [{"role": "system", "content": PROBE_SYSTEM}, *context, {"role": "user", "content": question}]
    response = llm.chat(messages)
    log.write("llm_call", step=1, model=llm.model, messages=messages, output=response.text,
              prompt_tokens=response.prompt_tokens, completion_tokens=response.completion_tokens,
              latency_ms=response.latency_ms)
    return expected.lower() in response.text.lower(), response.prompt_tokens


def report(llm, log, experiment: str, variant: str, context: list, probes: dict, **extra) -> None:
    text = " ".join(m["content"] for m in context)
    kept = [name for name, (_, expected) in probes.items() if expected.lower() in text.lower()]
    row = {"variant": variant, "context_tokens_estimate": sum(budget.estimate(m["content"]) for m in context),
           "kept": len(kept), "of": len(probes), "forgot": sorted(set(probes) - set(kept)), **extra}
    if llm:
        answers = {name: ask(llm, log, context, q, expected) for name, (q, expected) in probes.items()}
        row["answered"] = sum(ok for ok, _ in answers.values())
        row["mean_prompt_tokens"] = sum(t for _, t in answers.values()) // len(answers)
    log.write("experiment", experiment=experiment, **row)
    print(f"{experiment:<11} " + "  ".join(f"{k}={v}" for k, v in row.items()))


def short_term(llm, log) -> None:
    history = [m for user, reply in SESSION for m in ({"role": "user", "content": user},
                                                      {"role": "assistant", "content": reply})]
    for variant, strategy, size in (("window-4", "window", 4), ("window-8", "window", 8),
                                    ("window-all", "window", len(history)), ("summary", "summary", 0)):
        report(llm, log, "short_term", variant, shortterm.STRATEGIES[strategy](history, size), PROBES)


def long_term(llm, log, workdir: Path) -> None:
    """The same facts, some of them changed, stored with each design and read two weeks later."""
    saved = [("2026-11-20", "team_size", "6"), ("2026-11-20", "preferred_room", "R101 (Orchid)"),
             ("2026-11-27", "preferred_time", "morning"), ("2026-12-03", "team_size", "9"),
             ("2026-12-04", "preferred_room", "R201 (Banyan)")]
    events = ["booked R102 on 2026-11-25 10:00-11:00 for 6 (B0901)",
              "raised av ticket T1990 for R201", "cancelled B0902 (R101 on 2026-12-01), fee Rs 0",
              "booked R201 on 2026-12-08 14:00-15:00 for 9 (B0903)"]
    probes = {"team": ("How many people are in my team now?", "team size: 9"),
              "room": ("Which is my preferred room now?", "preferred room: R201"),
              "time": ("When do I prefer to meet?", "preferred time: morning"),
              "ticket": ("What was my projector ticket ID?", "T1990")}
    answers = {"team": "9", "room": "R201", "time": "morning", "ticket": "T1990"}
    for design in ("keyed", "append"):
        conn = init_db(workdir / f"{design}.db", reset=True)
        for day, key, value in saved:
            LongTermMemory(conn, "C001", date.fromisoformat(day), design).save_preference(key, value)
        for i, text in enumerate(events):
            LongTermMemory(conn, "C001", date(2026, 11, 25 + i), design).add_episode(text)
        message = "Book a room for my team, and what was my projector ticket?"
        lines = LongTermMemory(conn, "C001", date(2026, 12, 18), design).retrieve(message)
        stale = sum(("team size: 6" in line) or ("preferred room: R101" in line) for line in lines)
        context = [{"role": "system", "content": "Notes:\n" + "\n".join(lines)}]
        kept = [n for n, (_, wanted) in probes.items() if wanted in context[0]["content"]]
        row = {"variant": design, "lines": len(lines), "context_tokens_estimate": budget.estimate(context[0]["content"]),
               "kept": len(kept), "of": len(probes), "stale_values": stale}
        if llm:
            row["answered"] = sum(ask(llm, log, context, q, answers[n])[0] for n, (q, _) in probes.items())
        log.write("experiment", experiment="long_term", **row)
        print(f"{'long_term':<11} " + "  ".join(f"{k}={v}" for k, v in row.items()))
        conn.close()


def budgets(llm, log) -> None:
    """A crowded turn: long history, memory notes and large tool results."""
    chatter = [("Could you tell me again which rooms have a projector?",
                "Lotus, Banyan and Cedar have a projector. Tell me a date and time to check them.")]
    history = [m for user, reply in SESSION + chatter * 8 for m in ({"role": "user", "content": user},
                                                                    {"role": "assistant", "content": reply})]
    notes = ["- preferred room: R102 (Lotus)", "- team size: 7"] + [f"- past request {i}: booked R101" for i in range(6)]
    results = [{"decision": "{}", "observation": {"ok": True, "available_rooms": [{"room_id": "R301",
                "features": "projector, microphone " * 10}]}} for _ in range(3)]
    probes = {**{k: PROBES[k] for k in ("date", "booking", "ticket")},
              "preferred_room": ("Which is my preferred room?", "Lotus"),
              "team": ("How big is my team?", "team size: 7")}
    fixed = 1100  # about the system prompt with tools
    for limit in (1400, 1700, 2400):
        for strategy in ("priority", "proportional"):
            kept_history, kept_notes, _, used = budget.fit(fixed, history, notes, results, limit, strategy)
            context = [{"role": "system", "content": "Notes:\n" + "\n".join(kept_notes)}, *kept_history]
            report(llm, log, "budget", f"{strategy}-{limit}", context, probes, total=used["total"],
                   over_budget=used["over_budget"], **used["cut"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="do not call a model")
    parser.add_argument("--model")
    parser.add_argument("--log")
    args = parser.parse_args()
    config = load_config(model=args.model, log_path=args.log)
    log = EventLog(config.log_path)
    llm = None if args.offline else make_llm(config)
    log.write("run_start", agent="experiments", label="experiments", python=platform.python_version(),
              llm=llm.metadata() if llm else {"model": "none"}, settings=config.settings())
    try:
        with tempfile.TemporaryDirectory() as workdir:
            short_term(llm, log)
            long_term(llm, log, Path(workdir))
            budgets(llm, log)
    except LLMError as error:
        parser.error(f"{error} (use --offline to run without a model)")


if __name__ == "__main__":
    main()
