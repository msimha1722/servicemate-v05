# Tasks 5 and 6: Models, cost, changing rules, own improvement

Numbers are from `logs/final.jsonl` (code `dfc5800`, 8 December 2026) unless another log is named.

## Test environment

| Item | Value |
|---|---|
| Where | BITS Prayogshala (RunPod pod) |
| GPU | NVIDIA RTX PRO 4500 Blackwell, 32 GB, driver 595.112.07 |
| Inference | Ollama 0.40.21, one request at a time (batch size 1) |
| Python | 3.12.3, standard library only |
| Models | `qwen2.5:7b` (digest `845dbda0ea48`), `llama3.1:8b` (`46e0c10c039e`), both Q4_K_M |
| Settings | temperature 0.0, seed 42 (+1 per repeat), num_ctx 4096, num_predict 512 |
| Workload | 57 cases, 16 labelled runs and the memory experiments, 48 minutes |

Earlier runs may have used a different GPU, so speeds are compared only within the final run.

## 5(a) Model comparison

`qwen2.5:7b` (run `main`) against `llama3.1:8b` (run `model-2`). Quality: end-state success, first-action accuracy. Speed: mean ms per call, seconds per case. Cost: tokens per case.

| Measure (57 cases, three repeats) | `qwen2.5:7b` | `llama3.1:8b` |
|---|---|---|
| Passed | 165/171 | 139/171 |
| missing_details | 21/21 | 5/21 |
| returning_customer | 9/9 | 3/9 |
| multiple_asks | 18/24 | 21/24 |
| First action correct | 42/57 | 45/57 |
| Changes nobody asked for | 0 | 10 |
| Mean time per model call | 834 ms | 861 ms |
| Seconds per case | 2.04 | 1.95 |
| Tokens per case | 2901 | 2463 |

**Recommendation: `qwen2.5:7b`.** It passed far more cases and made no unrequested change, which matters more here than the 15% fewer tokens of `llama3.1:8b`. Speed is about the same. The prompt was refined mainly on Qwen after it became the default, which favours it; it also led on the same prompt in the first full run (87/105 against 58/105, `logs/lab_full_run1.jsonl`).

## 5(b) Optimisation

Shorter tool descriptions (`SERVICEMATE_COMPACT_TOOLS=1`, now the default): compare run `full-tools` (before) with `main` (after). The router, the code-only memory and rule answers, and ending a single request after its confirmed change also avoid model calls.

| Measure | Before (`full-tools`) | After (`main`) |
|---|---|---|
| Passed | 157/171 | 165/171 |
| Prompt tokens per request | 1259 | 1088 (14% fewer) |
| Model seconds per request | 0.77 | 0.79 |

It cuts tokens without losing quality. It did **not** make replies faster.

## 5(c) Monthly cost

```bash
python -m eval.cost logs/final.jsonl full-tools main --requests-per-day 200 --gpu-per-hour 0.71
```

| Per month (30 days) | Before | After |
|---|---|---|
| Hosted API, priced per token | $1.63 | $1.43 |
| Own GPU, busy time only | $0.91 | $0.93 |
| Own GPU, left on all month | $511 | $511 |

Assumptions:
- **Workload:** 200 requests a day, for example an office of 400 people where one in four sends two messages.
- **GPU price:** $0.71 per hour, worked out from the lab portal ($0.95 for 1 hour 20 minutes). The portal does not state a rate.
- **API price:** $0.20 per million tokens, in and out. This is an assumed figure for a small hosted model, not a quote.

At this workload the model is busy about 80 minutes a month, so a GPU left running is far more expensive than paying per token.

## 6. Changing rules

Rules are data in `rules/policy.json`; the version is chosen by the **session date**.

| Rule | Until 2026-12-09 | From 2026-12-10 |
|---|---|---|
| Cancel or move 1 day or less before the meeting | free | Rs 200 |
| Maximum booking length | 4 hours | 2 hours |

| Edge case | Expected | Case |
|---|---|---|
| Day before the change | old rule | R-01, R-04, R-06 |
| Effective day | new rule | R-02, R-05, R-07 |
| Booked before, cancelled after | new fee | R-03 |
| Moving a late booking | charged like cancelling | R-08 |

**Expected against actual:** the rule_change cases passed 30/30 in `main` (the baseline, without a loop, passed 24/30 of the same cases).

**Design decision the challenge forced:** a confirmation covers only the terms shown. If a pending cancellation is answered after the fee has changed (for example after a restart on a later date), ServiceMate shows the new terms and asks again (`_terms_changed` in `agent/conversation.py`, `tests/test_rules.py`).

## 6. Own improvement: end a single request after its confirmed change

**Why:** in the first full run the model carried on after a confirmed booking and proposed a second one nobody asked for (R-04, R-05). The receipt written from the tool result already answers a single request, so another model call can only repeat it or drift.

**How:** after a confirmed change, if the message clearly asked for one thing (one sentence, no "and", "also", "all" and the like), the turn ends with the receipt (`single_request` in `agent/conversation.py`). Anything else goes back to the model.

**Effect:** compare run `main` (on) with `no-early-finish` (off), same cases and repeats. `finished_after_change` lines in the log count how often it applied.

| Run | Passed | LLM calls | Tokens/case | Seconds/case | Extra changes |
|---|---|---|---|---|---|
| no-early-finish | 165/171 | 441 | 3342 | 2.24 | 0 |
| main | 165/171 | 394 | 2901 | 2.04 | 0 |

It applied 48 times. Quality is the same, with 11% fewer model calls, 13% fewer tokens and 9% less time per case. Neither run made an unrequested change, so the benefit measured here is cost, not safety.

**Limit:** the test for "one thing" is a word list. A single sentence that hides two requests without any of those words would end after the first.

### Also built: reply check (not claimed as the improvement)

`agent/grounding.py` checks the reason a room is rejected, room IDs and fee amounts against tool results. In the first two full runs it caught no clear error and raised false alarms, which were then fixed. It stays as a safety guard. In the final `main` run it checked 113 replies and replaced none.
