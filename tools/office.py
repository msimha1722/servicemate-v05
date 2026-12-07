"""Office facilities desk tools: rooms, bookings and maintenance tickets."""
from datetime import date

import rules
from tools.base import Param, Tool, ToolContext, ToolError

OPENS, CLOSES = "08:00", "20:00"
CATEGORIES = ("electrical", "plumbing", "av", "furniture", "hvac", "cleaning", "other")


def _check_slot(ctx: ToolContext, on: str, start_time: str, end_time: str) -> None:
    if date.fromisoformat(on) < ctx.session_date:
        raise ToolError("PAST_DATE", f"{on} is before today ({ctx.session_date}).")
    if end_time <= start_time:
        raise ToolError("INVALID_SLOT", "The end time must be after the start time.")
    if start_time < OPENS or end_time > CLOSES:
        raise ToolError("OUTSIDE_HOURS", f"Rooms can be booked only between {OPENS} and {CLOSES}.")


def _free_rooms(ctx: ToolContext, on: str, start_time: str, end_time: str, attendees: int = 1,
                ignore_booking: str = "") -> list:
    rows = ctx.conn.execute(
        "SELECT * FROM rooms WHERE capacity >= ? AND room_id NOT IN ("
        " SELECT room_id FROM bookings WHERE status = 'confirmed' AND date = ?"
        " AND start_time < ? AND end_time > ? AND booking_id != ?) ORDER BY capacity",
        (attendees, on, end_time, start_time, ignore_booking),
    ).fetchall()
    return [
        {"room_id": r["room_id"], "name": r["name"], "capacity": r["capacity"], "features": r["features"]}
        for r in rows
    ]


def _next_id(ctx: ToolContext, table: str, column: str, prefix: str, first: int) -> str:
    row = ctx.conn.execute(f"SELECT MAX(CAST(SUBSTR({column}, 2) AS INTEGER)) FROM {table}").fetchone()
    return f"{prefix}{(row[0] or first - 1) + 1}"


def check_room_availability(ctx, date, start_time, end_time, attendees=1):
    _check_slot(ctx, date, start_time, end_time)
    available = _free_rooms(ctx, date, start_time, end_time, attendees)
    listed = {r["room_id"] for r in available}
    unbooked = {r["room_id"] for r in _free_rooms(ctx, date, start_time, end_time)}
    excluded = [
        {"room_id": r["room_id"], "name": r["name"],
         "reason": f"too small, holds {r['capacity']}" if r["room_id"] in unbooked else "already booked"}
        for r in ctx.conn.execute("SELECT * FROM rooms ORDER BY room_id") if r["room_id"] not in listed
    ]
    return {"date": date, "start_time": start_time, "end_time": end_time,
            "available_rooms": available, "excluded_rooms": excluded}


def list_my_bookings(ctx):
    rows = ctx.conn.execute(
        "SELECT booking_id, room_id, date, start_time, end_time, attendees, status FROM bookings"
        " WHERE customer_id = ? AND status = 'confirmed' AND date >= ? ORDER BY date, start_time",
        (ctx.customer_id, ctx.session_date.isoformat()),
    ).fetchall()
    return {"bookings": [dict(r) for r in rows]}


def check_book_room(ctx, room_id, date, start_time, end_time, attendees, ignore_booking=""):
    """Checks a slot. ignore_booking is a booking being moved, which must not block itself."""
    _check_slot(ctx, date, start_time, end_time)
    decision = rules.evaluate("book_room", {"date": date, "start_time": start_time, "end_time": end_time},
                              ctx.session_date)
    if not decision.allowed:
        raise ToolError("RULE_REFUSED", decision.reason, data={"rule_version": decision.version})
    room = ctx.conn.execute("SELECT * FROM rooms WHERE room_id = ?", (room_id,)).fetchone()
    if room is None:
        raise ToolError("UNKNOWN_ROOM", f"There is no room {room_id}.")
    alternatives = {"alternatives": _free_rooms(ctx, date, start_time, end_time, attendees, ignore_booking)}
    if attendees > room["capacity"]:
        raise ToolError("OVER_CAPACITY", f"{room_id} holds {room['capacity']} people, not {attendees}.",
                        data=alternatives)
    mine = ctx.conn.execute(
        "SELECT booking_id FROM bookings WHERE customer_id = ? AND room_id = ? AND date = ?"
        " AND start_time = ? AND end_time = ? AND status = 'confirmed' AND booking_id != ?",
        (ctx.customer_id, room_id, date, start_time, end_time, ignore_booking),
    ).fetchone()
    if mine:
        raise ToolError("ALREADY_BOOKED",
                        f"You already hold booking {mine['booking_id']} for this slot. Nothing was changed.",
                        data={"booking_id": mine["booking_id"]})
    free = _free_rooms(ctx, date, start_time, end_time, ignore_booking=ignore_booking)
    if room_id not in {r["room_id"] for r in free}:
        raise ToolError("ROOM_UNAVAILABLE", f"{room_id} is already booked for part of that time.",
                        data=alternatives)
    return {"room_name": room["name"]}


def book_room(ctx, room_id, date, start_time, end_time, attendees):
    check_book_room(ctx, room_id, date, start_time, end_time, attendees)
    return _insert_booking(ctx, room_id, date, start_time, end_time, attendees)


def _insert_booking(ctx, room_id, date, start_time, end_time, attendees):
    booking_id = _next_id(ctx, "bookings", "booking_id", "B", 1001)
    ctx.conn.execute(
        "INSERT INTO bookings (booking_id, customer_id, room_id, date, start_time, end_time,"
        " attendees, status, created_on) VALUES (?,?,?,?,?,?,?,'confirmed',?)",
        (booking_id, ctx.customer_id, room_id, date, start_time, end_time, attendees,
         ctx.session_date.isoformat()),
    )
    return {"booking_id": booking_id, "room_id": room_id, "date": date,
            "start_time": start_time, "end_time": end_time, "attendees": attendees}


def _own_record(ctx, table: str, column: str, record_id: str, label: str):
    row = ctx.conn.execute(f"SELECT * FROM {table} WHERE {column} = ?", (record_id,)).fetchone()
    # Same wording for "missing" and "someone else's", so other records are not revealed.
    if row is None or row["customer_id"] != ctx.customer_id:
        code = "NOT_FOUND" if row is None else "NOT_OWNER"
        raise ToolError(code, f"No {label} {record_id} was found under your account.")
    return dict(row)


def _changeable_booking(ctx, booking_id, action):
    """The customer's own upcoming booking, with the rule decision for this action."""
    booking = _own_record(ctx, "bookings", "booking_id", booking_id, "booking")
    if booking["status"] == "cancelled":
        raise ToolError("ALREADY_CANCELLED", f"{booking_id} is already cancelled. Nothing was changed.")
    if booking["date"] < ctx.session_date.isoformat():
        raise ToolError("PAST_BOOKING", f"{booking_id} is in the past and cannot be changed.")
    decision = rules.evaluate(action, booking, ctx.session_date)
    if not decision.allowed:
        raise ToolError("RULE_REFUSED", decision.reason, data={"rule_version": decision.version})
    return {"booking": booking, "fee": decision.fee, "rule": decision.reason,
            "rule_version": decision.version}


def check_cancel_booking(ctx, booking_id):
    return _changeable_booking(ctx, booking_id, "cancel_booking")


def _mark_cancelled(ctx, booking_id, fee):
    ctx.conn.execute(
        "UPDATE bookings SET status = 'cancelled', cancelled_on = ?, fee = ? WHERE booking_id = ?",
        (ctx.session_date.isoformat(), fee, booking_id),
    )


def cancel_booking(ctx, booking_id):
    preview = check_cancel_booking(ctx, booking_id)
    _mark_cancelled(ctx, booking_id, preview["fee"])
    details = {key: preview["booking"][key]
               for key in ("room_id", "date", "start_time", "end_time", "attendees")}
    return {"booking_id": booking_id, "status": "cancelled", **details, "fee": preview["fee"],
            "rule_version": preview["rule_version"]}


def check_reschedule_booking(ctx, booking_id, **changes):
    preview = _changeable_booking(ctx, booking_id, "reschedule_booking")
    old = preview["booking"]
    new = {key: changes.get(key, old[key])
           for key in ("room_id", "date", "start_time", "end_time", "attendees")}
    if all(new[key] == old[key] for key in new):
        raise ToolError("NO_CHANGE", f"{booking_id} already has these details. Nothing was changed.",
                        data={"current": new})
    room = check_book_room(ctx, **new, ignore_booking=booking_id)
    return {**preview, "new": new, "room_name": room["room_name"]}


def reschedule_booking(ctx, booking_id, **changes):
    """Replaces a booking in one transaction: the old one is kept unless the new one is saved."""
    preview = check_reschedule_booking(ctx, booking_id, **changes)
    _mark_cancelled(ctx, booking_id, preview["fee"])
    created = _insert_booking(ctx, **preview["new"])
    return {**created, "replaced_booking_id": booking_id, "fee": preview["fee"],
            "rule_version": preview["rule_version"]}


def check_raise_ticket(ctx, location, category, description):
    existing = ctx.conn.execute(
        "SELECT ticket_id FROM tickets WHERE customer_id = ? AND LOWER(location) = LOWER(?)"
        " AND category = ? AND status = 'open'",
        (ctx.customer_id, location, category),
    ).fetchone()
    if existing:
        raise ToolError("ALREADY_OPEN",
                        f"Ticket {existing['ticket_id']} is already open for this. Nothing was changed.",
                        data={"ticket_id": existing["ticket_id"]})
    return {}


def raise_maintenance_ticket(ctx, location, category, description):
    check_raise_ticket(ctx, location, category, description)
    ticket_id = _next_id(ctx, "tickets", "ticket_id", "T", 2001)
    ctx.conn.execute(
        "INSERT INTO tickets VALUES (?,?,?,?,?,'open',?)",
        (ticket_id, ctx.customer_id, location, category, description, ctx.session_date.isoformat()),
    )
    return {"ticket_id": ticket_id, "location": location, "category": category, "status": "open"}


def get_ticket_status(ctx, ticket_id):
    ticket = _own_record(ctx, "tickets", "ticket_id", ticket_id, "ticket")
    return {key: ticket[key] for key in ("ticket_id", "location", "category", "status", "created_on")}


def get_booking_rules(ctx):
    return {**rules.current_rules(ctx.session_date), "summary": rules.describe(ctx.session_date)}


def _summarize_booking(args, preview):
    return (f"Book {preview['room_name']} ({args['room_id']}) on {args['date']} from "
            f"{args['start_time']} to {args['end_time']} for {args['attendees']} people")


def _summarize_cancel(args, preview):
    booking = preview["booking"]
    return (f"Cancel booking {args['booking_id']} ({booking['room_id']}, {booking['date']} "
            f"{booking['start_time']}-{booking['end_time']}). Fee: Rs {preview['fee']}. {preview['rule']}")


def _slot_text(booking):
    return (f"{booking['room_id']} on {booking['date']} {booking['start_time']}-{booking['end_time']} "
            f"for {booking['attendees']} people")


def _summarize_reschedule(args, preview):
    return (f"Move booking {args['booking_id']} from {_slot_text(preview['booking'])} to "
            f"{_slot_text(preview['new'])}. Fee: Rs {preview['fee']}. {preview['rule']}")


def _summarize_ticket(args, preview):
    return f"Raise a {args['category']} ticket for {args['location']}: {args['description']}"


DATE = Param("date", "date as YYYY-MM-DD")
START = Param("time", "start time as HH:MM, 24-hour")
END = Param("time", "end time as HH:MM, 24-hour")

TOOLS = [
    Tool("check_room_availability", "List rooms that are free for a date and time slot.",
         {"date": DATE, "start_time": START, "end_time": END,
          "attendees": Param("integer", "number of people", required=False)},
         check_room_availability),
    Tool("list_my_bookings",
         "List the customer's upcoming bookings with ID, room, date, time and attendees. Call this to "
         "find any of these before asking the customer, for example to cancel or move a booking.",
         {}, list_my_bookings),
    Tool("book_room", "Book one room. Needs customer confirmation.",
         {"room_id": Param("room_id", "room ID such as R102"), "date": DATE, "start_time": START,
          "end_time": END, "attendees": Param("integer", "number of people")},
         book_room, writes=True, check=check_book_room, summarize=_summarize_booking),
    Tool("cancel_booking", "Cancel one of the customer's bookings. Needs customer confirmation. If you do not know the "
         "booking ID, find it with list_my_bookings.",
         {"booking_id": Param("booking_id", "booking ID such as B1001")},
         cancel_booking, writes=True, check=check_cancel_booking, summarize=_summarize_cancel),
    Tool("reschedule_booking",
         "Move or change one of the customer's bookings (date, time, room or number of people) in one "
         "step. Give only what changes; everything else is kept. Use this instead of cancelling and "
         "booking again. Needs customer confirmation.",
         {"booking_id": Param("booking_id", "booking ID such as B1001"),
          "room_id": Param("room_id", "new room ID", required=False),
          "date": Param("date", "new date as YYYY-MM-DD", required=False),
          "start_time": Param("time", "new start time as HH:MM", required=False),
          "end_time": Param("time", "new end time as HH:MM", required=False),
          "attendees": Param("integer", "new number of people", required=False)},
         reschedule_booking, writes=True, check=check_reschedule_booking,
         summarize=_summarize_reschedule),
    Tool("raise_maintenance_ticket", "Report a maintenance problem. Needs customer confirmation.",
         {"location": Param("text", "room ID or place"),
          "category": Param("text", "kind of problem", choices=CATEGORIES),
          "description": Param("text", "short description of the problem")},
         raise_maintenance_ticket, writes=True, check=check_raise_ticket, summarize=_summarize_ticket),
    Tool("get_ticket_status", "Show the status of one of the customer's tickets.",
         {"ticket_id": Param("ticket_id", "ticket ID such as T2001")}, get_ticket_status),
    Tool("get_booking_rules", "Cancellation fee and maximum booking length in force today. Call this "
         "for any question about fees or rules; never answer from memory.", {}, get_booking_rules),
]
