# Failure notes (for Task 7(b))

## First lab run

Log: `logs/lab_check_run1.jsonl` (unedited). Model `llama3.1:8b` (Q4_K_M), Ollama 0.40.21, temperature 0, seed 42, one pass.
ReAct run `b2270eac`: 9/12. Baseline run `286a11e0`: 6/12.

| Case | What went wrong (step) | Evidence in the log | Fix |
|---|---|---|---|
| M1-03 | Plan: asked for the new date although it was given, and never looked up the booking | `llm_call` step 1, action `ask_user` | `list_my_bookings` and `cancel_booking` descriptions say to look details up first |
| M1-04 | Plan: asked for a booking ID it could look up; the second ask was dropped | `llm_call` step 1, action `ask_user` | Same as M1-03 |
| M1-11 | Observe: after a temporary failure the model gave up | `tool_call` `TOOL_UNAVAILABLE`, then `ask_user` | The tool layer retries once with the same action ID |
| M1-07 (passed) | Respond: said R101 was "not available" when it is too small | `tool_call` result, then `ask_user` message | Availability results now give the reason each room is excluded |

Limit of the end-state metric: refusal and "no change" cases pass whenever nothing changes, even if the reply gives a wrong reason (M1-07). Reply quality needs its own check.

These fixes were chosen after seeing these cases, so a better score on the same cases is not independent evidence.

## Second lab run (after the fixes above)

Log: `logs/lab_check_run2.jsonl` (unedited). Same model and settings, one pass.
ReAct run `015afece`: 9/12. Baseline run `3e163390`: 7/12.

| Case | Run 1 | Run 2 | What the log shows in run 2 |
|---|---|---|---|
| M1-11 | fail | pass | The retry booked on the second attempt |
| M1-03 | fail | fail | Still asks for the booking ID, although the message gives B1003 |
| M1-04 | fail | fail (further) | Looked up and cancelled B1003, then called `raise_maintenance_ticket` with empty `args` and asked the customer for details already given |
| M1-05 | pass | **fail** | Regression: after seeing availability it asked which room, although Lotus was requested |
| M1-07 | pass | pass | Reply still says R101 is "not available", although the result says "too small". The fix did not change the reply |

The pass count did not change: one case fixed, one regressed. Changing tool descriptions and results changes the prompt, which changes model behaviour in other cases.

Open causes:
- The prompt has no room list, so the model guessed that Lotus is R101 (it is R102) in both runs.
- The `MISSING_ARGUMENT` message says "Ask the customer" even when the customer already gave the detail.
- The placeholder prompt has no examples and no output checks beyond format (Task 2).

| Development run 2 (not final results) | ReAct | Baseline |
|---|---|---|
| End-state success | 9/12 | 7/12 |
| Model calls per case | 2.1 | 1.2 |
| Tokens per case (prompt + reply) | 1670 | 683 |
| Seconds per case | 1.5 | 1.1 |

## Third lab run: model check

Log: `logs/lab_check_run3_qwen.jsonl` (unedited). Same code as run 2, model `qwen2.5:7b` (Q4_K_M, digest `845dbda0ea48`), one pass.
ReAct run `e0f8bff9`: 8/12 (`llama3.1:8b` in run 2: 9/12).

| Case | `llama3.1:8b` | `qwen2.5:7b` | What Qwen did |
|---|---|---|---|
| M1-01 | pass | fail | Found two rooms and asked the customer to choose instead of booking one |
| M1-03 | fail: asked for the booking ID | fail: wrong result | Cancelled B1003, then booked with 10 people (the booking had 3), was refused for R101, and switched to R201 although "same room" was asked |
| M1-04 | fail | fail | Asked for the booking ID without calling `list_my_bookings` |
| M1-05 | fail | fail | Invented 10 attendees, so Lotus was excluded as too small; later invented room R103; one invalid output, recovered |
| M1-07 | pass, wrong explanation | pass, correct explanation | Said R101 is too small |

Totals for Qwen: 30 model calls, 28,046 tokens (Llama run 2: 25 calls, 20,035 tokens).

Causes on our side that this run exposed:
- `cancel_booking` returns only the ID, status and fee, so after cancelling the model no longer has the room, time or attendees.
- Moving a booking takes two separate changes. If the second fails or differs, the first has already happened.

Causes on the model or prompt side: both models guess or ask for details instead of following the prompt's "never guess" rule and looking them up.

## Fixes after the third run (not yet run on a model)

| Problem seen | Fix |
|---|---|
| Models guessed room IDs (Lotus as R101, a room R103) | The room list is now part of the tool description |
| After cancelling, the room, time and headcount were lost | `cancel_booking` returns them |
| Models asked for details already given | A missing-argument result now tells the model to use given or look-up details first |
| A move was two separate changes | New `reschedule_booking`: one confirmation, one transaction, old booking kept if anything fails |

The test cases are unchanged. These fixes were chosen after seeing their results.

## Fourth lab run (after the four fixes)

Log: `logs/lab_check_run4.jsonl` (unedited). `llama3.1:8b`, same settings, one pass.
ReAct run `db8d6a46`: 12/12. Baseline run `7a2d5cbc`: 9/12.

| Development run 4 (not final results) | ReAct | Baseline |
|---|---|---|
| End-state success | 12/12 | 9/12 |
| Multi-step cases (M1-01 to M1-03) | 3/3 | 1/3 |
| Failed cases | none | M1-01, M1-02, M1-04 |
| Model calls per case | 2.7 | 1.2 |
| Tokens per case (prompt + reply) | 2804 | 885 |
| Seconds per case | 2.4 | 1.0 |

- M1-03 now uses `reschedule_booking` with one confirmation. M1-04 looks up the booking, cancels it and raises the ticket. M1-05 asks only for the missing head count.
- Still wrong although passed: in M1-07 the reply says R101 is "not available"; it is too small.
- The room list and new tool made the prompt longer (first ReAct call about 590 tokens in run 2, about 775 now). This matters for the token budget (Task 4(e)).
- The fixes were chosen after seeing these 12 cases and there was one pass, so 12/12 is not independent evidence. Final results need the full test plan, including the other members' cases, with repeats.

## Found by tests before the next model run (7 and 8 December)

| Problem | How it was found | Fix |
|---|---|---|
| "Remember that ..." and "Forget that ..." messages reached the log in plain text | The log privacy test passed only because an earlier test had registered the note; it failed when run alone | Both phrasings are masked, and stored notes are registered when a session starts |
| A cancellation shown as free could be charged Rs 200 if confirmed after the rule changed | Reading the code while adding rule versions | The terms are checked again at confirmation and re-asked if different |
| The `priority` budget dropped the whole conversation but kept old bulky tool results | Offline budget experiment | Old results are condensed first |
| "I do not remember the ticket number" would be offered as a note, and "remove my team meeting" read as forgetting the team size | Reading the memory test cases against the patterns | Only instructions to remember count; memory targets must match exactly |

## Fifth lab run: first full run (8 December)

Log: `logs/lab_full_run1.jsonl` (unedited; renamed from `lab_full.jsonl`). 44 cases, prompt `v2`, Ollama 0.40.21, `llama3.1:8b` (`46e0c10c039e`) and `qwen2.5:7b` (`845dbda0ea48`), both Q4_K_M.

Same 35 single-session cases, 3 repeats:

| Setup | Run | Passed |
|---|---|---|
| ReAct, llama3.1:8b | `ec82dd83` | 58/105 |
| Baseline, llama3.1:8b | `c3c15d89` | 76/105 |
| ReAct, llama3.1:8b, short tool descriptions | `8102acb3` | 79/105 |
| ReAct, qwen2.5:7b | `512510fa` | 87/105 |

| What went wrong | Step | Evidence (case) |
|---|---|---|
| Prompt `v2` did worse than `v1`: the model wrote `ask_user` while naming a tool, or asked the customer to confirm instead of calling it | Plan | P-11, R-06, S-05; 28 invalid outputs in `ec82dd83` against 2 in `e233c8b9` |
| After a confirmed booking the model went on and proposed a second booking nobody asked for | Plan | R-04, R-05 (two bookings made, as the test answers yes) |
| Asked for a booking ID it could look up | Plan | M1-04, P-07 (both models) |
| One out-of-scope part made the model refuse the whole message | Plan | P-10 (qwen) |
| Ollama returned HTTP 500 | Model call | P-05, P-06 (qwen, every repeat) |
| Reply check flagged "You have already booked R102" as a false availability claim | Respond | M1-08 in `temp-0.3`, `temp-0.7`, `short-summary` |

The reply check fired 4 times in the whole run: 3 false alarms and 1 borderline ("R101 is not available for 20 people").

## Sixth lab run: second full run (8 December)

Log: `logs/lab_run2.jsonl` (unedited). Code `2e772ab`, 57 cases, prompt `v3`, `qwen2.5:7b` default.

| Measure | Run | Result |
|---|---|---|
| ReAct, all cases, 3 repeats | `5359e9a1` | 151/171 |
| ReAct, unseen cases H-01 to H-13 | `5359e9a1` | 29/39 |
| ReAct against baseline, same single-session cases | `5359e9a1`, `6e9d0504` | 119/138 against 103/138 |
| `llama3.1:8b`, same prompt | `a8b4c458` | 133/171 |

**29/39 is the independent figure.** The unseen cases were committed before the changes in `2e772ab`. Some fixes below were chosen from them, so later scores on H cases are not independent.

| What went wrong | Step | Evidence (case) |
|---|---|---|
| The prompt showed choices as `"a" \| "b"`; with two requests Qwen copied that, which is not JSON. Ollama's JSON mode then stopped with "token repeat limit reached" | Model call, Plan | M1-04, H-06 |
| Asked for a booking ID instead of looking it up | Plan | M1-04, H-04 |
| Sent `"R301 Cedar"` as the room ID | Act | P-11 |
| Asked for "only Orchid", proposed another room | Plan | H-13 |
| The reply check replaced a true statement about the customer's own booking; every hit in the run was a false alarm | Respond | M1-08, M1-02 |
| A reply claimed a cancellation that had not happened; it was blocked | Respond | H-06 (the guard worked) |

## Seventh lab run: third full run (8 December)

Log: `logs/lab_run3.jsonl` (unedited; named `final.jsonl` in the lab). Code `5197911`, 57 cases, prompt `v4`.

| Measure | Run | Result |
|---|---|---|
| ReAct, all cases, 3 repeats | `a93f2673` | 165/171 |
| ReAct, unseen cases (not independent, see above) | `a93f2673` | 39/39 |
| `llama3.1:8b`, same prompt | `10b53b32` | 143/171 |
| Early finish switched off | `8129ca1e` | 165/171 |

| What went wrong | Step | Evidence |
|---|---|---|
| `v4` showed `"action": "tool"` as its example value, and Qwen copied it when it only wanted to reply (message, but no tool name). The reply was rejected and retried | Model call, Plan | 94 invalid outputs and 32 stopped loops in `a93f2673`, against 8 and 0 in run 2 |
| After a successful change the customer then saw "I could not understand how to continue... Please rephrase" | Respond | 27 of 171 cases, 22 of them after a "Done" line; H-03, H-10 |
| A leaking tap filed as `cleaning`, not `plumbing` | Plan | P-05, all three repeats |
| Refused "pizza and AC" as a whole, although the reply said it could report the AC | Plan | P-10, all three repeats |

All 27 cases with the error text passed, because the test checks the database and not the wording of the reply. This is a limit of the evaluation.

Fixes made after this run (code only; the prompt is unchanged):

1. A `tool` action with no tool name, no arguments and a message is read as that reply (`prompting/parser.py`).
2. After a successful change, an empty `final` ends with the "Done" line, and a stopped loop says "Nothing else was changed." instead of the error text (`agent/react.py`).

Replaying the 507 rejected replies of this run (injected damage excluded) through the new parser: 410 are read as replies, 61 are empty finals after a change and 36 are still rejected. This is a check of the parser only, not a new result.

P-05 and P-10 are left unfixed and reported as limitations.

## Eighth lab run: final run (8 December)

Log: `logs/final.jsonl` (unedited). Code `dfc5800`. Chat sessions for the screenshots: `logs/demo.jsonl`.

| Measure | Run | Result |
|---|---|---|
| ReAct, all cases, 3 repeats | `37844aaa` | 165/171 |
| ReAct against baseline, same single-session cases | `37844aaa`, `ddc31748` | 132/138 against 102/138 |
| `llama3.1:8b` | `8810e976` | 139/171 |

The two fixes made after run 3 held: no `main` case showed the "could not understand" text (27 before), invalid outputs fell from 94 to 5 and stopped loops from 32 to 2.

Still failing, all three repeats: P-05 (leaking tap filed as `cleaning`) and P-10 (whole message refused). Both are known limitations. P-04 reached the step limit in two repeats.
