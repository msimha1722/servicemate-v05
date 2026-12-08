"""ServiceMate command-line chat.

    python main.py --user C001 --date 2026-12-05 --show-steps
"""
import argparse
import platform
from datetime import date

from agent.conversation import ConversationManager
from agent.logger import EventLog
from config import load_config
from db import init_db
from llm import LLMError, OllamaClient
from tools import ToolRegistry


def make_llm(config) -> OllamaClient:
    return OllamaClient(config.model, config.ollama_host, {
        "temperature": config.temperature, "seed": config.seed,
        "num_ctx": config.num_ctx, "num_predict": config.num_predict})


def print_step(record: dict) -> None:
    event = record["event"]
    if event == "route":
        print(f"  [route] {record['kind']}")
    elif event == "state":
        print(f"  [state] slots={record['slots']} pending={record['pending']} asking={record['asking']} "
              f"history={record['history_messages']}")
    elif event == "budget":
        print(f"  [budget] {record['total']}/{record['budget']} tokens (fixed {record['fixed']}, history "
              f"{record['history']}, memory {record['memory']}, results {record['observations']}) cut={record['cut']}")
    elif event == "llm_call":
        print(f"  [think/act] step {record['step']} ({record['prompt_tokens']}+"
              f"{record['completion_tokens']} tokens, {record['latency_ms']} ms)\n    {record['output'].strip()}")
    elif event in ("tool_check", "tool_call"):
        status = "ok" if record["ok"] else f"{record['error']}: {record.get('message', '')}"
        extra = record.get("result") or record.get("summary") or ""
        print(f"  [observe] {event} {record['tool']} -> {status} {extra if record['ok'] else ''}")
    elif event == "grounding" and not record["ok"]:
        print(f"  [guard] reply did not match tool results: {record['problems']}")
    elif event in ("invalid_output", "output_check_failed", "recovered", "self_confirmation",
                   "finished_after_change", "room_not_asked", "looked_up_for_model", "repeat_blocked", "false_claim_blocked", "loop_stopped", "llm_error"):
        print(f"  [guard] {event} {record.get('reason') or record.get('error') or ''}")


def parse_faults(values: list) -> dict:
    faults = {}
    for value in values:
        name, _, count = value.partition(":")
        faults[name] = int(count or 1)
    return faults


def main() -> None:
    parser = argparse.ArgumentParser(description="ServiceMate: office facilities desk assistant")
    parser.add_argument("--user", default="C001", help="customer ID, C001 to C004")
    parser.add_argument("--date", default=date.today().isoformat(), help="session date YYYY-MM-DD")
    parser.add_argument("--model", help="Ollama model name")
    parser.add_argument("--log", help="log file path")
    parser.add_argument("--reset", action="store_true", help="rebuild the synthetic database first")
    parser.add_argument("--show-steps", action="store_true", help="print the agent lifecycle")
    parser.add_argument("--fail", action="append", default=[], metavar="TOOL[:N]",
                        help="make a tool fail N times (to test recovery)")
    parser.add_argument("--crash-after-write", action="store_true",
                        help="exit right after the next change (to test restart)")
    args = parser.parse_args()

    config = load_config(model=args.model, log_path=args.log)
    conn = init_db(config.db_path, reset=args.reset)
    log = EventLog(config.log_path, echo=print_step if args.show_steps else None)
    llm = make_llm(config)
    log.write("run_start", agent="react", python=platform.python_version(), llm=llm.metadata(),
              settings=config.settings())
    registry = ToolRegistry(log, faults=parse_faults(args.fail))
    try:
        manager = ConversationManager(args.user, date.fromisoformat(args.date), conn, llm, registry,
                                      log, config, crash_after_write=args.crash_after_write)
    except (ValueError, LLMError) as error:
        parser.error(str(error))

    print(f"ServiceMate | customer {args.user} | {args.date} | model {config.model} | 'exit' to quit")
    notice = manager.startup_notice()
    if notice:
        print(f"\nServiceMate: {notice}")
    while True:
        try:
            message = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if message.lower() in ("exit", "quit"):
            break
        if message:
            print(f"ServiceMate: {manager.handle(message)}")


if __name__ == "__main__":
    main()
