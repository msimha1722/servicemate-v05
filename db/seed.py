"""Synthetic starting data. None of these people or records are real."""

CUSTOMERS = [
    ("C001", "Asha Rao", "Finance"),
    ("C002", "Vikram Nair", "Engineering"),
    ("C003", "Meera Iyer", "HR"),
    ("C004", "Rahul Das", "Sales"),
]

ROOMS = [
    ("R101", "Orchid", 4, 1, "whiteboard"),
    ("R102", "Lotus", 8, 1, "projector, whiteboard"),
    ("R201", "Banyan", 12, 2, "video conference, projector"),
    ("R301", "Cedar", 30, 3, "projector, microphone"),
]

# booking_id, customer_id, room_id, date, start, end, attendees, status, created_on
BOOKINGS = [
    ("B1001", "C001", "R102", "2026-12-14", "10:00", "11:00", 6, "confirmed", "2026-12-01"),
    ("B1002", "C002", "R201", "2026-12-14", "10:00", "11:00", 10, "confirmed", "2026-12-01"),
    ("B1003", "C001", "R101", "2026-12-18", "15:00", "16:00", 3, "confirmed", "2026-12-02"),
    ("B1004", "C003", "R301", "2026-12-15", "09:00", "12:00", 25, "confirmed", "2026-12-02"),
]

# ticket_id, customer_id, location, category, description, status, created_on
TICKETS = [
    ("T2001", "C002", "R201", "av", "Projector flickers", "open", "2026-12-01"),
    ("T2002", "C001", "Floor 1 pantry", "plumbing", "Tap leaking", "resolved", "2026-11-28"),
]


def seed(conn) -> None:
    conn.executemany("INSERT INTO customers VALUES (?,?,?)", CUSTOMERS)
    conn.executemany("INSERT INTO rooms VALUES (?,?,?,?,?)", ROOMS)
    conn.executemany(
        "INSERT INTO bookings (booking_id, customer_id, room_id, date, start_time, end_time,"
        " attendees, status, created_on) VALUES (?,?,?,?,?,?,?,?,?)",
        BOOKINGS,
    )
    conn.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?,?)", TICKETS)
