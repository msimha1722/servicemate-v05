# ServiceMate: team task split (draft)

Group 112, variant V05: Office facilities desk, "Changing rules" challenge.
Submission deadline: 11 December 2026.

## Owners

| Role | Name / BITS ID | Part | Marks covered |
|---|---|---|---|
| M1 (lead) | 2025AA05213 | Core agent, tools, ReAct, design | Task 1, Task 3 |
| M2 | _fill in_ | Prompting, structured output, reply quality | Task 2, Task 7(a) |
| M3 | _fill in_ | State, memory, privacy, token budget | Task 4 |
| M4 | _fill in_ | Changing rules, own improvement, models and cost, test runner | Task 5, Task 6 |

## M1: Core agent and tools

- **Code:** `main.py`, `agent/`, `llm/`, `tools/`, `db/`, logging.
- **Build:** command-line chat (`--user`, `--date`), synthetic database, tools with input and ownership checks, confirmation before changes, no duplicate changes, own ReAct loop with stop rules, resume after restart.
- **Evaluate:** ReAct loop against a simpler baseline (3c), failure and restart tests (3d).
- **Report:** service description, architecture diagram, pattern choice, lifecycle with tokens (Task 1), Task 3.

## M2: Prompting and structured output

- **Code:** `prompting/` (system prompt file, output schema, validation, recovery).
- **Build:** system prompt with at least one measured improvement; structured output for each turn; format and business-rule checks; a recovery strategy for failed outputs.
- **Evaluate:** at least two prompting approaches, with hard cases (missing details, several requests) reported separately; recovery success rate; generation settings per kind of turn; reply quality on a defined scale and sample (7a).
- **Report:** Task 2, Task 7(a).

## M3: Memory

- **Code:** `memory/` (state, short-term, long-term, privacy, token budget).
- **Build:** conversation state kept outside the LLM; long-term memory with retrieval and ranking; update changed facts; forget everywhere; ask before saving preferences; answer "What do you remember about me?"; separate customers; no personal data in the log.
- **Evaluate:** two or more short-term strategies (tokens used, what is forgotten); one alternative long-term design; two budget strategies; at least three sessions on different dates, each a fresh program start.
- **Report:** Task 4.

## M4: Changing rules, models and cost

- **Code:** `rules/` (versioned rules with effective dates), `eval/` (test runner), the own-improvement module.
- **Build:** apply the rule version valid on the session date; one extra improvement beyond the brief.
- **Evaluate:** rule edge cases (the day before, the effective day, a booking made before the change and cancelled after); at least two LLMs on the test cases; one optimisation measured before and after; monthly cost from logged tokens.
- **Report:** Task 5, Task 6.

## Getting started

1. Accept the GitHub invitation, then clone the repository.
2. Set your own name and e-mail for it: `git config user.name "..."` and `git config user.email "..."`.
3. Run the unit tests (no model needed): `python -m unittest discover -s tests -t .`
4. Create your branch, for example `git checkout -b m2-prompting`.
5. To try a real model, follow "Run in BITS Prayogshala" in the README.
6. Push your branch and open a pull request.

## Everyone

- Write at least 8 test cases for your own part (32 or more in total). Together they must cover: missing details, several requests in one message, out-of-scope requests, multi-step tasks with the expected end state of the data, business-rule refusals, and a returning customer over three or more sessions.
- Work on your own branch, commit from your own GitHub account, and open a pull request.
- Review one other member's pull request: M1 reviews M2, M2 reviews M3, M3 reviews M4, M4 reviews M1. The author fixes what the review finds.
- Report every number from the log file. Do not edit the log.
- Use synthetic data only. Do not commit keys.
- Note any AI assistance you used, so it can be disclosed in the report. You must be able to explain and run your own code.
- Video (12 to 20 minutes, equal shares): show your commits, explain one design decision, run your part or its test, and describe one problem you solved.

## How the parts connect

M1 provides a runnable core with a bare placeholder behind each interface below. Each owner replaces their placeholder.

| Interface | Owner | Purpose |
|---|---|---|
| `prompting.build_messages(context)` | M2 | Builds the messages sent to the LLM |
| `prompting.parse(raw_reply)` | M2 | Returns a checked structured result or an error |
| `memory.load(user_id, session_date, message)` | M3 | Returns the memory text to put in the prompt |
| `memory.update(user_id, session_date, turn)` | M3 | Saves what should be remembered |
| `memory.trim_history(history)` | M3 | Short-term memory: which recent messages stay in the prompt |
| `memory.redact(text)` | M3 | Masks personal details before they reach the log |
| `rules.evaluate(action, record, session_date)` | M4 | Returns allowed or refused, fee, reason and rule version |

M4: `rules.evaluate` is also called with `reschedule_booking`. Decide which fee or notice rule applies to a move, so that moving cannot be used to avoid a cancellation rule.

M1 has written a basic test runner (`eval/runner.py`) and 12 test cases (`eval/cases/m1_tools_react.jsonl`) that M4 can extend; each member adds a case file in the same format.

Handover date for M2, M3 and M4: _fill in_. Final lab runs can start only after all parts are merged.
