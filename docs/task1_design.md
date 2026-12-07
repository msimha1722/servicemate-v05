# Task 1: Design (draft)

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

Take this from the final lab log:

```bash
python -m eval.lifecycle logs/final.jsonl
```

Pick one multi-step conversation (for example case M1-01) and paste the output here with a short explanation of each stage.
