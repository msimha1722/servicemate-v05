# ServiceMate: office facilities desk assistant

AIMLCZG521 Conversational AI, Assignment 1. Group 112, variant V05 (office facilities desk, changing rules).

ServiceMate checks and books meeting rooms, cancels bookings and raises maintenance tickets. All data is synthetic.

## Requirements

- Python 3.10 or later. No third-party Python packages.
- [Ollama](https://ollama.com) with the model `qwen2.5:7b` (set `SERVICEMATE_MODEL` to use another).

## Run in BITS Prayogshala

The pod is wiped when a session ends, so run the setup in every new session:

```bash
bash scripts/lab_setup.sh
```

In the lab, clone this private repository (GitHub asks for your own access token) or upload a zip of it with the JupyterLab upload button.

## Team

See [TEAM_TASKS.md](TEAM_TASKS.md) for status and open work. Design notes per task are in `docs/`; failures found so far are in [docs/failure_notes.md](docs/failure_notes.md). Parts of this project were written with AI assistance (Claude Code).

## Commands

Chat, showing each step of the agent:

```bash
python main.py --user C001 --date 2026-12-05 --reset --show-steps
```

Memory after a restart: say "I prefer the Lotus room", answer yes, exit, then start on a later date (without `--reset`) and ask "What do you remember about me?":

```bash
python main.py --user C001 --date 2026-12-07 --show-steps
```

Changing rules: the same cancellation before and after 10 December:

```bash
python main.py --user C001 --date 2026-12-13 --reset --show-steps
```

Recovery from a tool failure:

```bash
python main.py --user C001 --date 2026-12-05 --reset --show-steps --fail book_room:1
```

Crash right after a change, then start again without `--crash-after-write` and `--reset`:

```bash
python main.py --user C001 --date 2026-12-05 --reset --crash-after-write
```

Unit tests (no model needed):

```bash
python -m unittest discover -s tests -t .
```

All measurements for the report, into one log (needs a model):

```bash
bash scripts/run_experiments.sh logs/final.jsonl
```

Result tables, cost and one conversation's lifecycle, all built from the log:

```bash
python -m eval.summarize logs/final.jsonl
```

```bash
python -m eval.cost logs/final.jsonl full-tools main
```

```bash
python -m eval.lifecycle logs/final.jsonl
```

Settings are listed in `.env.example`.

## Layout

| Path | Contents |
|---|---|
| `main.py` | Command-line chat |
| `agent/` | Conversation manager, router, ReAct loop, baseline, receipts, reply check, logger |
| `llm/` | Ollama client and a scripted stand-in for tests |
| `tools/` | Tool definitions, validation, confirmation gate, duplicate protection |
| `db/` | SQLite schema and synthetic data |
| `prompting/` | Prompt files, message builder, output parser and checks |
| `memory/` | Short-term, long-term, token budget, privacy |
| `rules/` | Business rules by date |
| `eval/` | Test cases, runner, experiments, summaries, cost |
| `tests/` | Unit tests |

## Log

One JSON object per line. Each has `ts`, `run_id` and `event`, plus customer ID, session date, conversation ID and (in test runs) case ID. Events include `run_start` (Python, Ollama version, model digest, options), `llm_call` (messages, output, tokens, latency), `tool_check`, `tool_call`, `confirmation`, guard events and `case_result`. Names, e-mail addresses and phone numbers are masked before writing.
