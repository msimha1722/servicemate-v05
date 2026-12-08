# Task 3: Tools and ReAct

Numbers are from `logs/final.jsonl` (code `dfc5800`, 8 December 2026) unless another log is named.

## 3(a) Tools and safety checks

| Tool | Changes data | Inputs |
|---|---|---|
| `check_room_availability` | No | date, start_time, end_time, attendees (optional) |
| `list_my_bookings` | No | none |
| `book_room` | Yes | room_id, date, start_time, end_time, attendees |
| `cancel_booking` | Yes | booking_id |
| `reschedule_booking` | Yes | booking_id, plus any of room_id, date, start_time, end_time, attendees |
| `raise_maintenance_ticket` | Yes | location, category, description |
| `get_ticket_status` | No | ticket_id |
| `get_booking_rules` | No | none |

**Checks in code:** types and formats, unknown arguments rejected, past dates, opening hours, room capacity, double booking, record ownership, maximum booking length on the session date.

**Confirmation:** a change is first validated without writing, then the customer is asked. The write method refuses to run without a confirmed action ID.

**No duplicate changes, in two layers:**
1. Each confirmed action has an ID stored in the same transaction as the change. Replaying it returns the stored result.
2. A new request for the same thing is refused (`ALREADY_BOOKED`, `ALREADY_CANCELLED`, `ALREADY_OPEN`).

## 3(b) ReAct loop

Think (model returns a JSON decision), act (the code checks and runs one tool), observe (the result goes back to the model), repeat.

| Stop rule | Value |
|---|---|
| Final answer, question to the customer, or refusal | ends the turn |
| Change needs confirmation | pauses the task |
| Maximum steps per task | 6 |
| Invalid outputs tolerated | 2 |
| Single request whose change was confirmed | ends without another model call |
| Model asks for confirmation itself | sent back once |
| Model asks for a booking ID | the code lists the customer's bookings and continues |
| Another room after "only <room>" | refused; the loop stops at the second try |
| Identical failed call | blocked; the loop stops at the second block |
| Temporary tool failure | the tool layer retries once after 0.5 s with the same action ID |
| Model unreachable | stops and says nothing further changed |

## 3(c) Baseline

`agent/baseline.py` plans all tool calls in one model call and runs them without seeing results.

Metrics:
- **End-state success:** the database matches the expected state. This measures whether the job was really done.
- **Model calls and tokens per case:** cost.
- **Time per case:** speed.
- **Tool errors and guard events:** how often safety nets were needed.

| Metric | ReAct | Baseline |
|---|---|---|
| End-state success | 132/138 | 102/138 |
| Model calls per case | 2.48 | 1.20 |
| Tokens per case | 3131 | 990 |
| Seconds per case | 2.17 | 0.73 |
| Changes nobody asked for (all its cases) | 0 | 9 |

Same 46 single-session cases, three repeats each (`main` against `baseline`).

| Category | ReAct | Baseline |
|---|---|---|
| multi_step | 15/15 | 0/15 |
| missing_details | 21/21 | 12/21 |
| rule_change | 30/30 | 24/30 |
| multiple_asks | 18/24 | 21/24 |

- **ReAct better, M1-02 (3 against 0):** the second step depends on the first result. R201 is taken, so another room must be chosen; the baseline planned both before seeing that.
- **Baseline better, P-05 and P-10 (3 against 0):** two requests in one message. ReAct filed a leaking tap as `cleaning` (P-05) and refused the whole message although one part was in scope (P-10).

ReAct costs about three times the tokens and time for 30 more passed case runs out of 138.

## 3(d) Failures and restart

| Likely failure | Handling | Test |
|---|---|---|
| Room already taken | Alternatives returned; the loop adapts | M1-02 |
| Over capacity | Refused with rooms that fit | M1-07 |
| Another customer's booking | Refused without revealing it | M1-06 |
| Booking service down once | Retried once; the action ID prevents a duplicate | M1-11 |
| Booking service stays down | Honest failure, no change | M1-12 |
| Same request twice | Second one refused | M1-08 |
| A move fails halfway | One transaction; the old booking stays | `tests/test_tools.py` |
| Model claims success falsely | Message replaced | `tests/test_agent.py` |
| Crash with a pending confirmation | Asked again after restart | `tests/test_agent.py` |
| Crash after the change | Reported, not repeated | `tests/test_agent.py` |
| Crash in the middle of the loop | Resumes from saved steps | `tests/test_agent.py` |
