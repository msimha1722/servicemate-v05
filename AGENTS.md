# AGENTS.md: guide for coding agents

## Start here

1. Read `TEAM_TASKS.md`. Ask the person which open item they are taking.
2. Run the unit tests before changing anything. No model is needed.

```bash
python -m unittest discover -s tests -t .
```

## Project

ServiceMate is a chat assistant for an office facilities desk: meeting room bookings and maintenance tickets. It is a graded group assignment (AIMLCZG521 Conversational AI, Assignment 1), Group 112, variant V05. The special challenge is **changing rules**: apply the rule version valid on the session date. Submission is due **11 December 2026**. All data is synthetic.

The assistant asks for missing details, confirms before any change, remembers customers across sessions, refuses out-of-scope requests and never claims a change that did not happen.

## How a message flows

`main.py` → `agent/conversation.py`. Memory questions, preference statements, rule questions and clearly stated single requests are handled by code (`memory/`, `agent/router.py`). Everything else goes to the ReAct loop in `agent/react.py`: the model returns one JSON decision, the code checks it and runs one tool, and the result goes back to the model.

| Path | Contents |
|---|---|
| `main.py`, `agent/`, `llm/` | Chat, conversation manager, router, ReAct loop, baseline, reply check, log |
| `tools/`, `db/` | Tools, confirmation gate, duplicate protection, SQLite |
| `prompting/` | Prompt files, message builder, output parser and value checks |
| `memory/` | Short-term, long-term, token budget, privacy |
| `rules/` | `policy.json` rule versions and `evaluate()` |
| `eval/` | Test cases, runner, experiments, summaries, cost |
| `tests/` | Unit tests |

Python 3.10 or later, standard library only. The model runs through Ollama. Settings are in `config.py` and `.env.example`.

## Do not break these

- A change needs the customer's confirmation and an action ID (`tools/registry.py`).
- Replaying an action must not change data twice.
- The customer ID comes from the application, never from model output.
- Success messages come from tool results (`agent/receipts.py`).
- Another customer's records and memory are never shown or changed.
- A preference is saved only after consent; forgetting removes it everywhere.
- Every model call and tool call is logged, with personal details masked.
- Rule answers use the version valid on the session date.
- Test cases stay fixed once the final runs start.

## Working rules

- Work on a branch, commit from the member's own account and open a pull request.
- Report numbers only from real runs in the log. Never edit a log file or invent a result.
- Use synthetic data only. Never commit keys or `.env`.
- Disclose AI assistance in the report.
- Explain your changes to the person in plain words. They must be able to explain and run this code themselves in the demo video.

Running with a model: in BITS Prayogshala run `bash scripts/lab_setup.sh` in every new session, then see `README.md`. Copy results out before the session ends.
