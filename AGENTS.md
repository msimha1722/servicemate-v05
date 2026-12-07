# AGENTS.md: guide for coding agents

## Start here

1. Ask the person which member they are (1 to 4). Work only on that part.
2. Read `TEAM_TASKS.md` (who owns what) and the section for that member below.
3. Run the unit tests before changing anything. No model is needed.

```bash
python -m unittest discover -s tests -t .
```

## Project

ServiceMate is a chat assistant for an office facilities desk: meeting room bookings and maintenance tickets. It is a graded group assignment (AIMLCZG521 Conversational AI, Assignment 1), Group 112, variant V05. The special challenge is **changing rules**: apply the rule version valid on the session date. Submission is due **11 December 2026**. All data is synthetic.

The assistant must ask for missing details, confirm before any change, remember customers across sessions, refuse out-of-scope requests and never claim a change that did not happen.

## How a message flows

`main.py` → `agent/conversation.py` → `agent/router.py`, which picks one of:

- **faq:** a fixed answer, no model call.
- **workflow:** one clearly stated request (list bookings, cancel a booking, ticket status), no model call.
- **agent:** the ReAct loop in `agent/react.py`. The model returns one JSON decision, the code checks it and runs one tool, and the result goes back to the model.

A tool that changes data pauses for a yes or no, which code reads, not the model.

| Path | Contents | Owner |
|---|---|---|
| `main.py`, `agent/`, `llm/`, `tools/`, `db/` | Chat, loop, tools, database, log | Member 1 |
| `prompting/` | System prompt, message builder, output checks | Member 2 |
| `memory/` | Short-term and long-term memory, privacy | Member 3 |
| `rules/`, `eval/` | Date-based rules, test runner | Member 4 |
| `tests/` | Unit tests; add a file for your part | All |

Python 3.10 or later, standard library only. The model runs through Ollama (`llama3.1:8b` by default). Settings are in `config.py` and `.env.example`.

## Do not break these

- A change needs the customer's confirmation and an action ID (`tools/registry.py`).
- Replaying an action must not change data twice.
- The customer ID comes from the application, never from model output.
- Success messages come from tool results (`agent/receipts.py`).
- Another customer's records are never shown or changed.
- Every model call and tool call is logged, with names, e-mail addresses and phone numbers masked.

## Member 1: core agent and tools

Built. Left to do: final lab numbers (`docs/task3_tools.md`), a real agent lifecycle from the final log (`docs/task1_design.md`), review of Member 2's pull request.

## Member 2: prompting and structured output (Tasks 2, 7a)

Interface, imported as `prompting`:

- `build_messages(context) -> list`. Keys: `session_date` (a `date`), `customer_id`, `tools` (text), `history`, `memory` (text), `user_message`, `observations`.
- `parse(raw) -> TurnResult(thought, action, tool, args, message)`, raising `ParseError`. `action` is `tool`, `ask_user`, `final` or `refuse`. `agent/react.py` depends on these names.

Build: improve the prompt at least once with before and after numbers; compare at least two prompting approaches, reporting hard cases separately; format and business-rule checks with a recovery strategy; generation settings per kind of turn; reply quality on a defined scale and sample.

Watch for:

- `system_prompt.txt` is filled with `str.format`, so literal braces are doubled.
- `llm.chat()` accepts per-call settings such as `temperature`, but `agent/react.py` does not pass any yet. Agree that change with Member 1.
- Keep the old prompt runnable (for example behind an environment variable) and log which one ran, so the comparison can be reproduced.
- Known failures to improve on are in `docs/failure_notes.md`.

## Member 3: state, memory, privacy (Task 4)

Interface in `memory/__init__.py`:

- `load(user_id, session_date, message) -> str`: memory text for the prompt.
- `update(user_id, session_date, turn)`: `turn` is `{"user": ..., "assistant": ...}`.
- `trim_history(history) -> list`: currently the last 8 messages.
- `redact(text) -> str`: used by the logger on every record.

Build: long-term memory with retrieval and ranking; changed facts replace old ones; forget removes a fact everywhere; ask before saving preferences; answer "What do you remember about me?"; compare two short-term strategies, one alternative long-term design and two token budget strategies; at least three sessions on different dates, each a fresh program start.

Watch for:

- These functions receive no database connection. Tests and the test runner use temporary databases, and `--reset` deletes the database file. Agree with Member 1 on how to pass storage in; do not hard-code the default path.
- Conversation history is also saved in the `checkpoints` table, so "forget" must cover it.
- Asking permission and answering memory questions may need changes in `agent/conversation.py`. Agree these with Member 1.

## Member 4: changing rules, models and cost (Tasks 5, 6)

Interface in `rules/__init__.py`: `evaluate(action, record, session_date) -> RuleDecision(allowed, fee, reason, version)`. `record` is the booking row, including `date` and `created_on`. It is called from `tools/office.py` for `cancel_booking` and `reschedule_booking`.

Build: rule versions with effective dates; edge cases (day before, effective day, booked before the change and cancelled after); one improvement beyond the brief; compare at least two models (`--model`); one optimisation measured before and after; monthly cost from logged tokens.

Watch for:

- Moving a booking must not be a way to avoid a cancellation rule.
- A question such as "what is the cancellation fee?" has no tool or fixed answer yet. It must give the version valid on the session date.

## Test cases

Add at least 8 to `eval/cases/<your_name>.jsonl`, one JSON object per line. Copy the format of `eval/cases/m1_tools_react.jsonl` and use your own ID prefix (`M2-01`). The runner loads every file in that folder. The team needs 30 or more in total.

## Running with a model

In BITS Prayogshala, run `bash scripts/lab_setup.sh` in every new session (the pod is wiped when it ends), then see `README.md` for the commands. Copy results out before the session ends.

## Working rules

- Work on your own branch, commit from your own account and open a pull request. Review order: Member 1 reviews 2, 2 reviews 3, 3 reviews 4, 4 reviews 1.
- Change another member's files only after agreeing it with them.
- Report numbers only from real runs in the log. Never edit a log file or invent a result.
- Use synthetic data only. Never commit keys or `.env`.
- Disclose AI assistance in the report.
- Explain your changes to the person in plain words. They must be able to explain and run this code themselves in the demo video.

A part is done when the unit tests pass, its test cases run, its results come from a log, and its report section is written.
