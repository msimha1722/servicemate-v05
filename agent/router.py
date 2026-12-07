"""Chooses the simplest pattern that can serve a message.

faq      - fixed answer, no model call
workflow - one fixed tool path for a clearly stated single request, no model call
agent    - everything else goes to the ReAct loop
"""
import re
from dataclasses import dataclass, field
from datetime import date

import rules


@dataclass
class Route:
    kind: str
    answer: str = ""
    tool: str = ""
    args: dict = field(default_factory=dict)


FAQS = [
    (r"(hi|hello|hey)( there)?", "Hello. I can check and book meeting rooms, cancel your bookings "
                                 "and raise maintenance tickets."),
    (r"(what are |what're )?(the )?(office|desk|booking|room) (hours|timings)",
     "Rooms can be booked between 08:00 and 20:00."),
    (r"(what can you do|help)", "I can check room availability, book, move or cancel rooms, list your "
                                "bookings, raise maintenance tickets and check their status."),
]

# Questions about rules are answered by code from the version valid on the session date.
RULE_QUESTION = (r"(?:(?:what is |what's |what are )?(?:the )?(?:current )?(?:cancellation (?:fee|charges?|policy|rules?)"
                 r"|booking rules)(?: today| now)?"
                 r"|how much (?:does it cost|is it|do (?:i|you) charge) to cancel(?: a booking| a room)?"
                 r"|how long can i book a room(?: for)?)")

# Each pattern must match the whole message, so requests with extra asks reach the agent.
WORKFLOWS = [
    (r"(?:please )?cancel (?:my )?booking (B\d{4})", "cancel_booking", ("booking_id",)),
    (r"(?:please )?(?:show|list)(?: me)? my bookings", "list_my_bookings", ()),
    (r"(?:what is |what's )?(?:the )?status of (?:my )?ticket (T\d{4})", "get_ticket_status", ("ticket_id",)),
]


def route(message: str, session_date: date = None) -> Route:
    text = message.strip().rstrip(".?! ")
    if session_date and re.fullmatch(RULE_QUESTION, text, re.IGNORECASE):
        return Route("faq", answer=rules.describe(session_date))
    for pattern, answer in FAQS:
        if re.fullmatch(pattern, text, re.IGNORECASE):
            return Route("faq", answer=answer)
    for pattern, tool, names in WORKFLOWS:
        match = re.fullmatch(pattern, text, re.IGNORECASE)
        if match:
            return Route("workflow", tool=tool, args=dict(zip(names, match.groups())))
    return Route("agent")


def format_workflow_result(tool: str, data: dict) -> str:
    if tool == "list_my_bookings":
        if not data["bookings"]:
            return "You have no upcoming bookings."
        return "Your upcoming bookings:\n" + "\n".join(
            f"- {b['booking_id']}: {b['room_id']} on {b['date']} {b['start_time']}-{b['end_time']}"
            for b in data["bookings"])
    if tool == "get_ticket_status":
        return f"Ticket {data['ticket_id']} ({data['category']}, {data['location']}) is {data['status']}."
    return str(data)
