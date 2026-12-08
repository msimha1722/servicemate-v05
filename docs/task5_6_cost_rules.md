# Tasks 5 and 6: Models, cost, changing rules, own improvement (draft)

Results are filled in only from the final lab log.

## 5(a) Model comparison

`qwen2.5:7b` (run `main`) against `llama3.1:8b` (run `model-2`). Quality: end-state success, first-action accuracy. Speed: mean ms per call, seconds per case. Cost: tokens per case.

`qwen2.5:7b` became the default after the first full run: on the same 35 single-session cases with prompt `v2` it passed 87/105 against 58/105 (`logs/lab_full_run1.jsonl`).

## 5(b) Optimisation

Shorter tool descriptions (`SERVICEMATE_COMPACT_TOOLS=1`, now the default): compare run `full-tools` (before) with `main` (after). The router, the code-only memory and rule answers, and ending a single request after its confirmed change also avoid model calls.

## 5(c) Monthly cost

```bash
python -m eval.cost logs/final.jsonl full-tools main --requests-per-day 200
```

State the assumptions it prints and justify the daily workload. Check the GPU and API prices before quoting them.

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

**Design decision the challenge forced:** a confirmation covers only the terms shown. If a pending cancellation is answered after the fee has changed (for example after a restart on a later date), ServiceMate shows the new terms and asks again (`_terms_changed` in `agent/conversation.py`, `tests/test_rules.py`).

## 6. Own improvement: end a single request after its confirmed change

**Why:** in the first full run the model carried on after a confirmed booking and proposed a second one nobody asked for (R-04, R-05). The receipt written from the tool result already answers a single request, so another model call can only repeat it or drift.

**How:** after a confirmed change, if the message clearly asked for one thing (one sentence, no "and", "also", "all" and the like), the turn ends with the receipt (`single_request` in `agent/conversation.py`). Anything else goes back to the model.

**Effect:** compare run `main` (on) with `no-early-finish` (off), same cases and repeats. `finished_after_change` lines in the log count how often it applied.

| Run | Passed | LLM calls | Tokens/case | Seconds/case | Extra changes |
|---|---|---|---|---|---|
| no-early-finish | | | | | |
| main | | | | | |

**Limit:** the test for "one thing" is a word list. A single sentence that hides two requests without any of those words would end after the first.

### Also built: reply check (not claimed as the improvement)

`agent/grounding.py` checks the reason a room is rejected, room IDs and fee amounts against tool results. In the first two full runs it caught no clear error and raised false alarms, which were then fixed. It stays as a safety guard; report its hits from the final log.
