# Task 2: Prompting and structured output (draft)

Results are filled in only from the final lab log.

## 2(a) System prompt

Files: `prompting/prompts/system_v1.txt` (first version) and `system_v2.txt` (improved).

| Change in v2 | Failure it targets (development runs, `failure_notes.md`) |
|---|---|
| Decision order: refuse, look up, ask, act | Asked for details a tool could find (M1-03, M1-04) |
| "If the customer named a room, use that room" | Asked which room although one was named (M1-05) |
| Several requests done one after another | Second request dropped (M1-04) |
| Tomorrow's date given | Relative dates |
| Explain with the reason from the Observation | Wrong reason in the reply (M1-07) |
| `intent` and `missing` fields | Needed to measure understanding separately from the end state |

## 2(b) Structured output and prompting methods

`{intent, missing, thought, action, tool, args, message}`; `action` is `tool`, `ask_user`, `final` or `refuse`.

Compared: zero-shot (`v1`, `v2`) and few-shot (`v2_fewshot`, examples that share no data with the test cases).

Metrics: end-state success (was the job done), first-action accuracy and first-intent accuracy (was the request understood), prompt tokens (cost). `v1` has no `intent` field, so its intent accuracy is not comparable. Report missing_details and multiple_asks separately.

| Run label | Passed | missing_details | multiple_asks | First action | First intent | Prompt tokens |
|---|---|---|---|---|---|---|
| prompt-v1 | | | | | n/a | |
| main (v2) | | | | | | |
| prompt-fewshot | | | | | | |

## 2(c) Checking and recovery

| Layer | Where | Checks |
|---|---|---|
| Format | `prompting/parser.py` | JSON object, allowed action, required fields |
| Invented values | `prompting/checks.py` | booking ID, ticket ID and head count must come from the customer, memory or a tool |
| Business rules | `tools/`, `rules/` | dates, hours, capacity, ownership, rule version |

Recovery, cheapest first: (1) repair locally (code fence, extra text, trailing comma, tool name written as action) with no model call; (2) send the exact problem back and retry at temperature 0.3; (3) after 2 failures stop, say so, change nothing.

Not checked: dates and times, because "tomorrow" and "3 pm" are rewritten by the model.

| Damage injected | Cases | Repaired locally | Recovered by retry | Cases still passed |
|---|---|---|---|---|
| prose around JSON | | | | |
| truncated | | | | |
| unknown action | | | | |

## 2(d) Generation settings

| Setting | Value | Used for |
|---|---|---|
| temperature | 0.0 | decisions (tool and argument choice) |
| retry temperature | 0.3 | retry after a rejected output, so it is not simply repeated |
| num_predict | 512 | reply space |
| seed | 42, +1 per repeat | repeatability |

Evidence: runs `temp-0.3` and `temp-0.7` against `main`, three repeats each, same case files.
