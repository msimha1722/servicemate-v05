# Task 2: Prompting and structured output (draft)

Numbers are from `logs/final.jsonl` (code `dfc5800`, 8 December 2026) unless another log is named.

## 2(a) System prompt

Files in `prompting/prompts/`: `system_v1.txt` (first), `system_v2.txt`, `system_v3.txt` and `system_v4.txt` (current).

| Change in v2 | Failure it targets (development runs, `failure_notes.md`) |
|---|---|
| Decision order: refuse, look up, ask, act | Asked for details a tool could find (M1-03, M1-04) |
| "If the customer named a room, use that room" | Asked which room although one was named (M1-05) |
| Several requests done one after another | Second request dropped (M1-04) |
| Tomorrow's date given | Relative dates |
| Explain with the reason from the Observation | Wrong reason in the reply (M1-07) |
| `intent` and `missing` fields | Needed to measure understanding separately from the end state |

`v2` did **worse** than `v1` in the first full lab run (31/44 for `v1`; 73/132, about 24/44, for `v2` with `llama3.1:8b`), so it was rewritten:

| Change in v3 | Failure in `v2` (`logs/lab_full_run1.jsonl`) |
|---|---|
| `thought` comes first and lists what is already known | Asked for details written in the message (R-08, P-05) |
| "Calling the tool is how you confirm" | Asked the customer to confirm instead of acting (R-06, P-11, S-05) |
| "Never ask the customer for an ID" | Asked for a booking ID (M1-04, P-07) |
| Refuse only if every part is outside scope | Refused a whole message for one part (P-10) |
| A confirmed change is complete; change nothing else | Proposed an unrequested second booking (R-04, R-05) |

These changes were chosen from the 44 original cases. The 13 cases `H-01` to `H-13` were committed before the change; report them separately as the independent check.

`v3` on the second full run (`logs/lab_run2.jsonl`) passed 151/171, with 29/39 on the unseen cases, against 45/57 and 7/13 for `v2` (one pass) on the same model. `v4` then changed two things:

| Change in v4 | Failure in `v3` |
|---|---|
| Choices written as a list of words instead of `"a" \| "b"` | Qwen copied the syntax into its reply, breaking the JSON (M1-04, H-06) |
| A named room is used; another is chosen only if the customer allows it | Proposed another room although "only Orchid" was asked (H-13) |

`v4` had a side effect (`logs/lab_run3.jsonl`): its example value `"action": "tool"` was copied into plain replies, which were then rejected. The prompt was left as it is and the parser now reads such a reply as a reply.

## 2(b) Structured output and prompting methods

`{thought, intent, action, tool, args, missing, message}`; `action` is `tool`, `ask_user`, `final` or `refuse`.

Compared: zero-shot (`v1` to `v4`) and few-shot (`v4_fewshot`, examples that share no data with the test cases).

Metrics: end-state success (was the job done), first-action accuracy and first-intent accuracy (was the request understood), prompt tokens (cost). `v1` has no `intent` field, so its intent accuracy is not comparable. Report missing_details and multiple_asks separately.

| Run label | Passed | Unseen (H) | missing_details | multiple_asks | First action | First intent | Prompt tokens |
|---|---|---|---|---|---|---|---|
| prompt-v1 | 51/57 | 11/13 | 7/7 | 5/8 | 12/19 | n/a | 787 |
| prompt-v2 | 51/57 | 10/13 | 6/7 | 4/8 | 14/19 | 12/13 | 948 |
| prompt-v3 | 53/57 | 12/13 | 7/7 | 5/8 | 15/19 | 8/13 | 1096 |
| main (v4), first pass | 55/57 | 13/13 | 7/7 | 6/8 | 14/19 | 12/13 | 1143 |
| prompt-fewshot | 50/57 | 9/13 | 6/7 | 3/8 | 17/19 | 13/13 | 1442 |

One pass of the 57 cases each; prompt tokens are the mean per model call. `v4` is kept: it passed most cases. The few-shot prompt chose the first action and intent best, but finished the fewest cases and cost the most tokens.

Read these with care: the gaps are a few cases in one pass, and every version ran with the same code checks, which cover some of an older prompt's mistakes. The unseen cases are not independent for `v4`; the independent figure is 29/39, from `v3` on `logs/lab_run2.jsonl`.

## 2(c) Checking and recovery

| Layer | Where | Checks |
|---|---|---|
| Format | `prompting/parser.py` | JSON object, allowed action, required fields |
| Invented values | `prompting/checks.py` | booking ID, ticket ID and head count must come from the customer, memory or a tool |
| Named room | `prompting/checks.py` | after "only <room>", another room is not booked |
| Business rules | `tools/`, `rules/` | dates, hours, capacity, ownership, rule version |

Also: a reply that asks the customer to confirm is sent back once, and a single clearly stated request ends after its confirmed change without another model call.

Recovery, cheapest first: (1) repair locally (code fence, extra text, trailing comma, tool name written as action, missing action, tool call written as a reply, reply marked as a tool call, copied list of choices) with no model call; (2) send the exact problem back and retry at temperature 0.3; (3) after 2 failures stop and change nothing more. If nothing was changed the customer is told to rephrase; after a successful change only the receipt and "Nothing else was changed." are shown.

Not checked: dates and times, because "tomorrow" and "3 pm" are rewritten by the model.

| Damage injected | Cases | Repaired locally | Recovered by retry | Cases still passed |
|---|---|---|---|---|
| prose around JSON | 25 | 24 of 24 | not needed | 23/25 |
| truncated | 25 | 0 of 24 | 24 of 24 | 23/25 |
| unknown action | 25 | 0 of 24 | 24 of 24 | 21/25 |

The first reply of each damaged case was altered (24 of 25 cases made a model call). Without damage the same cases passed 23/25.

## 2(d) Generation settings

| Setting | Value | Used for |
|---|---|---|
| temperature | 0.0 | decisions (tool and argument choice) |
| retry temperature | 0.3 | retry after a rejected output, so it is not simply repeated |
| num_predict | 512 | reply space |
| seed | 42, +1 per repeat | repeatability |

Same 25 cases, three repeats each:

| Temperature | Passed | First action | Cases with the same result in all three repeats | Invalid outputs |
|---|---|---|---|---|
| 0.0 (`main`) | 69/75 | 24/27 | 25/25 | 4 |
| 0.3 | 72/75 | 24/27 | 23/25 | 5 |
| 0.7 | 69/75 | 22/27 | 21/25 | 6 |

0.3 passed three more case runs, but 0.0 is kept for decisions because the same request then gives the same result, which matters when a decision changes data. The difference in passes is too small to settle on this sample.
