# Task 4: State and memory (draft)

Results are filled in only from the final lab log.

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
| window-4 | | | | |
| window-8 | | | | |
| summary | | | | |

Why `summary` is the default: in the first full run (`logs/lab_full_run1.jsonl`) the model answered 4 of 5 questions with it and 1 of 5 with `window-8`, using fewer tokens. It forgets free text such as the meeting's purpose.

## 4(c) Long-term memory

SQLite table `memories`: preferences (semantic) and past requests (episodic, written from tool results). Preferences are found by fixed patterns (`memory/extract.py`).

Rejected: asking the model to extract facts (costs tokens each turn and can invent facts). The price of patterns is that unusual phrasings are missed.

Retrieval: all current preferences, then the 3 best past requests. Score = 2 x share of words in common with the message + recency (halves every 14 days).

Alternative tested (`SERVICEMATE_MEMORY=append`): keep every statement and retrieve the best 4 entries.

| Design | Lines sent | Facts kept | Stale values sent | Answered |
|---|---|---|---|---|
| keyed | | | | |
| append | | | | |

Forgetting deletes the rows (`PRAGMA secure_delete` overwrites them) and clears the session history, because a fact can be repeated or reworded in any message.

## 4(d) Privacy rules

- A preference is saved only after the customer says yes.
- Past requests (bookings, tickets) are saved as service history; they are listed on request and can be forgotten.
- "What do you remember about me?" is answered by code from the database.
- Every query is filtered by customer ID, which the application sets.
- The log masks names, e-mail addresses, phone numbers, preference statements, notes and the memory block of each prompt.

Limits: a personal detail said without a recognised phrase ("I have a bad back") is not detected, so it is neither saved nor masked.

## 4(e) Token budget

Context 4096 tokens: 512 for the reply, 3584 for the prompt. Never cut: system prompt with tools, current message, latest tool result. Tokens are estimated at 4 characters each; compare with `prompt_tokens` in the log and report the error.

| Strategy | Rule |
|---|---|
| `priority` (default) | condense old tool results, then drop oldest history, then lowest-ranked memory |
| `proportional` | history 50%, memory 15%, tool results 35% of the free space |

| Variant | Total tokens | Over budget | Facts kept | Answered |
|---|---|---|---|---|
| priority-1400 | | | | |
| proportional-1400 | | | | |
| priority-1700 | | | | |
| proportional-1700 | | | | |
