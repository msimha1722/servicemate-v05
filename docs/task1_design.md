# Task 1: Design

## 1(a) Service description

**Users:** employees of one office who need meeting rooms or have a facilities problem.

**ServiceMate mainly does three things:**
1. Finds free meeting rooms and books them.
2. Lists, moves and cancels the customer's own bookings.
3. Raises maintenance tickets and reports their status.

**It must never:** change data without the customer's confirmation, act on or reveal another customer's records, say a change happened when it did not, or take on requests outside the facilities desk.

## 1(b) Architecture

```mermaid
flowchart TD
    U[User: command line<br/>main.py] --> CM[Conversation manager<br/>agent/conversation.py]
    CM --> R[Router<br/>agent/router.py]
    R -->|FAQ| CM
    R -->|fixed workflow| TR
    R -->|agent| RA[ReAct loop<br/>agent/react.py]
    RA --> P[Prompting<br/>prompting/]
    RA --> L[LLM: Ollama<br/>llm/client.py]
    RA --> TR[Tool registry<br/>tools/registry.py]
    TR --> T[Tools<br/>tools/office.py]
    T --> RU[Rules<br/>rules/]
    T --> DB[(SQLite database<br/>db/database.py)]
    CM --> S[(Conversation state<br/>checkpoints table)]
    CM --> M[Memory<br/>memory/]
    M --> LTM[(Long-term memory<br/>memories table)]
    RU --> POL[(Rule versions<br/>rules/policy.json)]
    RA --> G[Reply check<br/>agent/grounding.py]
    RA --> LOG[(Log<br/>agent/logger.py)]
    TR --> LOG
```

## Design choices and rejected alternatives

| Choice | Rejected | Reason |
|---|---|---|
| Own ReAct loop in plain Python | Agent framework | Every step, stop rule and log line is visible and explainable |
| JSON action format, checked in code | Free-text "Thought/Action" parsing | Easier to validate and recover from |
| Confirmation read by code (yes/no) | Letting the model decide whether the customer agreed | A model error must not change data |
| Success messages written from tool results | Model-written confirmations | Prevents claims of changes that did not happen |
| Customer ID set by the application | Customer ID as a tool argument | The model cannot reach another customer's records |
| SQLite with transactions | JSON files | A change and its action record are saved together |
| Local model through Ollama | Hosted API | No keys or rate limits; model digest and quantization can be recorded |
| Router before the agent | Sending everything to the agent | Fixed requests need no model call |

## 1(c) Choosing the pattern

| Request | Pattern | Reason |
|---|---|---|
| "What are the booking hours?" | Fixed answer, no agent | Static fact |
| "What is the cancellation fee?" | Code answer from the rule version, no agent | Must be exact for the session date |
| "Forget my team size" | Code, no agent | Deleting data must not depend on the model |
| "Show my bookings" | Workflow | One known read, no decision needed |
| "Cancel booking B1001" | Workflow with confirmation | Tool and argument are fully stated |
| "I need a room tomorrow" | Agent (asks for details) | Details are missing |
| "Find a room for 10 and book it" | Agent (ReAct) | The booking depends on what availability returns |
| "Cancel my booking on the 18th and report a broken chair" | Agent (ReAct) | Two asks, one needing a lookup first |

## 1(d) Agent lifecycle

Case M1-02, run `main` (`37844aaa`), conversation `bbf4ce67` in `logs/final.jsonl`. Reproduce with:

```bash
python -m eval.lifecycle logs/final.jsonl bbf4ce67
```

Request: "Book room R201 on 2026-12-14 from 10:00 to 11:00 for 8 people. If it is taken, book another free room that fits."

| Stage | What happened | Tokens (prompt + reply) | Time |
|---|---|---|---|
| Understand | Router found no fixed path: agent | no model call | |
| Plan, step 1 | `book_room` R201 | 920 + 151 | 1129 ms |
| Act, observe | Check refused it: "R201 is already booked for part of that time" | no model call | |
| Plan, step 2 | Replanned: `book_room` R301 | 1151 + 125 | 885 ms |
| Respond | "Please confirm: Book Cedar (R301) ..." | no model call | |
| Act | Customer said yes; booking B1005 written with an action ID | no model call | |
| Plan, step 3 | Model wrote a reply but marked it `tool`; the parser read it as a reply | 1551 + 95 | 892 ms |
| Respond | "Done: booking B1005 is confirmed for R301 ..." | no model call | |

Total: 3622 prompt and 371 reply tokens in three model calls. The prompt grows at each step because earlier results are sent back.
