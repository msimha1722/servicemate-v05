# ServiceMate: office facilities desk assistant

AIMLCZG521 Conversational AI, Assignment 1. Group 112, variant V05 (office facilities desk, changing rules).

ServiceMate checks and books meeting rooms, cancels bookings and raises maintenance tickets. All data is synthetic.

## Requirements

- Python 3.10 or later. No third-party Python packages.
- [Ollama](https://ollama.com) with the model `llama3.1:8b` (set `SERVICEMATE_MODEL` to use another).

## Run in BITS Prayogshala

The pod is wiped when a session ends, so run the setup in every new session:

```bash
bash scripts/lab_setup.sh
```

In the lab, clone this private repository (GitHub asks for your own access token) or upload a zip of it with the JupyterLab upload button.

## Team

See [TEAM_TASKS.md](TEAM_TASKS.md) for who owns which part and how the parts connect. Development run results are in [docs/failure_notes.md](docs/failure_notes.md).

## Commands

Chat, showing each step of the agent:

```bash
python main.py --user C001 --date 2026-12-05 --reset --show-steps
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

Test cases, ReAct loop and baseline:

```bash
python -m eval.runner --agent react --repeat 3 --log logs/final.jsonl
```

```bash
python -m eval.runner --agent baseline --repeat 3 --log logs/final.jsonl
```

Result tables and agent lifecycle, both built from the log:

```bash
python -m eval.summarize logs/final.jsonl
```

```bash
python -m eval.lifecycle logs/final.jsonl
```

## Layout

| Path | Contents |
|---|---|
| `main.py` | Command-line chat |
| `agent/` | Conversation manager, router, ReAct loop, baseline, receipts, logger |
| `llm/` | Ollama client and a scripted stand-in for tests |
| `tools/` | Tool definitions, validation, confirmation gate, duplicate protection |
| `db/` | SQLite schema and synthetic data |
| `prompting/` | System prompt, message builder, output checks |
| `memory/` | State, memory, privacy |
| `rules/` | Business rules by date |
| `eval/` | Test cases, runner, log summaries |
| `tests/` | Unit tests |

## Log

One JSON object per line. Each has `ts`, `run_id` and `event`, plus customer ID, session date, conversation ID and (in test runs) case ID. Events include `run_start` (Python, Ollama version, model digest, options), `llm_call` (messages, output, tokens, latency), `tool_check`, `tool_call`, `confirmation`, guard events and `case_result`. Names, e-mail addresses and phone numbers are masked before writing.

## AI assistance

AI assistance (Claude) was used to design and write code. List the details for each member in the report.
