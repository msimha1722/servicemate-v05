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

## 6. Own improvement: replies checked against tool results

Why: in development case M1-07 the reply said a room was "not available" when it was too small, and the end-state check passed. `agent/grounding.py` checks the reason a room is rejected, room IDs and fee amounts, and replaces a wrong reply with one written from the tool results.

Effect: `grounding` lines in the log record every violation. Report how many replies were checked, how many failed, and read each failure to count false alarms.
