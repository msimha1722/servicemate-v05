"""Statements about changes are written by code from tool results, never by the model."""
import re


def receipt(tool: str, data: dict) -> str:
    if tool == "book_room":
        return (f"Done: booking {data['booking_id']} is confirmed for {data['room_id']} on {data['date']} "
                f"{data['start_time']}-{data['end_time']}.")
    if tool == "cancel_booking":
        return f"Done: booking {data['booking_id']} is cancelled. Fee: Rs {data['fee']}."
    if tool == "reschedule_booking":
        return (f"Done: booking {data['replaced_booking_id']} was moved. New booking {data['booking_id']} is "
                f"confirmed for {data['room_id']} on {data['date']} {data['start_time']}-{data['end_time']} "
                f"for {data['attendees']} people. Fee: Rs {data['fee']}.")
    if tool == "raise_maintenance_ticket":
        return f"Done: ticket {data['ticket_id']} is open for {data['location']}."
    return "Done."


CLAIMS = {
    "book_room": r"\b(i(?:'ve| have)? (?:successfully )?(?:booked|reserved)|(?:has|have) been (?:successfully )?(?:booked|reserved)|booking (?:is|was) (?:confirmed|successful|complete)|successfully booked)\b",
    "cancel_booking": r"\b(i(?:'ve| have)? (?:successfully )?cancell?ed|(?:has|have) been (?:successfully )?cancell?ed|cancellation (?:is|was) (?:confirmed|successful|complete)|successfully cancell?ed)\b",
    "reschedule_booking": r"\b(i(?:'ve| have)? (?:successfully )?(?:moved|rescheduled)|(?:has|have) been (?:successfully )?(?:moved|rescheduled)|successfully (?:moved|rescheduled))\b",
    "raise_maintenance_ticket": r"\b(i(?:'ve| have)? (?:successfully )?(?:raised|created|logged)|ticket (?:has been|was) (?:successfully )?(?:raised|created|logged)|successfully (?:raised|created))\b",
}


def unsupported_claims(message: str, completed_tools: set) -> list:
    """Changes the message claims although no such change succeeded in this task."""
    completed = set(completed_tools)
    if "reschedule_booking" in completed:  # a move both cancels and books
        completed |= {"book_room", "cancel_booking"}
    if {"book_room", "cancel_booking"} <= completed:
        completed.add("reschedule_booking")
    completed_tools = completed
    return [tool for tool, pattern in CLAIMS.items()
            if tool not in completed_tools and re.search(pattern, message, re.IGNORECASE)]
