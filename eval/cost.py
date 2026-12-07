"""Task 5(c): monthly cost from the tokens and times in the log.

    python -m eval.cost logs/final.jsonl main compact --requests-per-day 200

Two views: a self-hosted GPU (busy time, or a pod left running) and a hosted API priced per
token. The prices are assumptions: pass your own and state them in the report.
"""
import argparse

from agent.logger import read_log


def per_request(records: list, label: str) -> dict:
    runs = {r["run_id"] for r in records if r["event"] == "run_start" and r.get("label") == label}
    mine = [r for r in records if r["run_id"] in runs]
    requests = sum(r["event"] == "user_message" for r in mine)
    calls = [r for r in mine if r["event"] == "llm_call"]
    if not requests:
        raise SystemExit(f"No run labelled {label!r} in this log.")
    return {"requests": requests,
            "prompt": sum(r["prompt_tokens"] for r in calls) / requests,
            "reply": sum(r["completion_tokens"] for r in calls) / requests,
            "seconds": sum(r["latency_ms"] for r in calls) / 1000 / requests}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("log")
    parser.add_argument("labels", nargs="+", help="run labels to compare, before then after")
    parser.add_argument("--requests-per-day", type=int, default=200)
    parser.add_argument("--gpu-per-hour", type=float, default=0.54, help="assumed USD per GPU hour")
    parser.add_argument("--price-in", type=float, default=0.20, help="assumed USD per million prompt tokens")
    parser.add_argument("--price-out", type=float, default=0.20, help="assumed USD per million reply tokens")
    args = parser.parse_args()
    records = read_log(args.log)
    month = args.requests_per_day * 30
    print(f"Assumptions: {args.requests_per_day} requests/day, 30 days; GPU ${args.gpu_per_hour}/h; "
          f"API ${args.price_in} in and ${args.price_out} out per million tokens.\n")
    print("| Run | Requests measured | Prompt tokens/request | Reply tokens/request | Model s/request "
          "| API $/month | GPU busy $/month | GPU always on $/month |\n|---|---|---|---|---|---|---|---|")
    for label in args.labels:
        m = per_request(records, label)
        api = month * (m["prompt"] * args.price_in + m["reply"] * args.price_out) / 1e6
        busy = month * m["seconds"] / 3600 * args.gpu_per_hour
        print(f"| {label} | {m['requests']} | {m['prompt']:.0f} | {m['reply']:.0f} | {m['seconds']:.2f} "
              f"| {api:.2f} | {busy:.2f} | {24 * 30 * args.gpu_per_hour:.0f} |")


if __name__ == "__main__":
    main()
