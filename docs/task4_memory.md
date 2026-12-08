# Task 4: State and memory

Numbers are from `logs/final.jsonl` (code `dfc5800`, 8 December 2026) unless another log is named.

## 4(a) Conversation state

Kept in code and saved to the `checkpoints` table after every step: `history`, `slots` (details mentioned), `task` (steps of an unfinished request), `pending` (change awaiting yes/no), `to_ask` and `asking` (preferences awaiting consent). The log has a `state` line after every turn; `--show-steps` prints it. A new date starts a new conversation; unfinished work is carried over.

## 4(b) Short-term memory

| Strategy | What is sent |
|---|---|
| `window` (8 messages) | the last messages word for word |
| `summary` (default) | the last 2 messages plus details taken from earlier ones by code; a later value replaces an earlier one |

Measure with `python -m eval.experiments` on its fixed first session: facts kept, facts the model can still answer, tokens.

| Variant | Tokens | Kept | Answered | Forgot |
|---|---|---|---|---|
| window-4 | 34 | 1/5 | 0/5 | booking, date, purpose, ticket |
| window-8 | 71 | 2/5 | 0/5 | booking, date, purpose |
| window-all (for reference) | 119 | 5/5 | 2/5 | none |
| summary | 67 | 4/5 | 4/5 | purpose |

`summary` is the default: it answered most questions with fewer tokens than `window-8`. It forgets free text such as the meeting's purpose. On the 57 test cases the two made no difference (55/57 each, first pass), because those conversations are short.

## 4(c) Long-term memory

SQLite table `memories`: preferences (semantic) and past requests (episodic, written from tool results). Preferences are found by fixed patterns (`memory/extract.py`).

Rejected: asking the model to extract facts (costs tokens each turn and can invent facts). The price of patterns is that unusual phrasings are missed.

Retrieval: all current preferences, then the 3 best past requests. Score = 2 x share of words in common with the message + recency (halves every 14 days).

Alternative tested (`SERVICEMATE_MEMORY=append`): keep every statement and retrieve the best 4 entries.

| Design | Lines sent | Facts kept | Stale values sent | Answered |
|---|---|---|---|---|
| keyed | 6 | 4/4 | 0 | 3/4 |
| append | 4 | 3/4 | 1 | 2/4 |

`keyed` is kept: it never sent an outdated value. It uses more tokens (91 against 47, estimated).

Forgetting deletes the rows (`PRAGMA secure_delete` overwrites them) and clears the session history, because a fact can be repeated or reworded in any message.

## 4(d) Privacy rules

- A preference is saved only after the customer says yes.
- Past requests (bookings, tickets) are saved as service history; they are listed on request and can be forgotten.
- "What do you remember about me?" is answered by code from the database.
- Every query is filtered by customer ID, which the application sets.
- The log masks names, e-mail addresses, phone numbers, preference statements, notes and the memory block of each prompt.

Limits: a personal detail said without a recognised phrase ("I have a bad back") is not detected, so it is neither saved nor masked.

## 4(e) Token budget

Context 4096 tokens: 512 for the reply, 3584 for the prompt. Never cut: system prompt with tools, current message, latest tool result. Tokens are estimated at 4 characters each. Over 2817 model calls the estimate was 6.2% below the real `prompt_tokens` on average (mean absolute error 6.6%, range -26% to +3%). The largest real prompt was 2276 tokens, so the limit was never reached in the test cases.

| Strategy | Rule |
|---|---|
| `priority` (default) | condense old tool results, then drop oldest history, then lowest-ranked memory |
| `proportional` | history 50%, memory 15%, tool results 35% of the free space |

| Variant | Total tokens | Over budget | Facts kept | Answered |
|---|---|---|---|---|
| priority-1400 | 1392 | no | 2/5 | 1/5 |
| proportional-1400 | 1418 | **yes** | 2/5 | 1/5 |
| priority-1700 | 1696 | no | 2/5 | 1/5 |
| proportional-1700 | 1639 | no | 2/5 | 1/5 |

These use a long synthetic conversation with deliberately small limits, to force cuts. `priority` is the default: it stayed within every limit. The two did not differ in facts kept. The "Answered" column is weak evidence: with five questions, the unlimited-enough setting (2400) scored 3/5 in `logs/lab_run3.jsonl` and 1/5 in the final run, although the experiment code and its prompts did not change.
