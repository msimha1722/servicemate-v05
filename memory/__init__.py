"""State, memory and privacy (Task 4). One Memory object serves one customer on one date."""
from memory import budget, extract, shortterm
from memory.longterm import LongTermMemory
from memory.privacy import redact

EPISODES = {
    "book_room": "booked {room_id} on {date} {start_time}-{end_time} for {attendees} ({booking_id})",
    "cancel_booking": "cancelled {booking_id} ({room_id} on {date}), fee Rs {fee}",
    "reschedule_booking": "moved {replaced_booking_id} to {booking_id}: {room_id} on {date} "
                          "{start_time}-{end_time}, fee Rs {fee}",
    "raise_maintenance_ticket": "raised {category} ticket {ticket_id} for {location}",
}


class Memory:
    def __init__(self, conn, customer_id, session_date, config):
        self.config = config
        self.store = LongTermMemory(conn, customer_id, session_date, config.memory_design)
        self.store.preferences()  # registers stored notes with the log redaction before anything is logged

    def load(self, message: str) -> list:
        return self.store.retrieve(message)

    def trim_history(self, history: list) -> list:
        return shortterm.STRATEGIES[self.config.short_term](history, self.config.window_size)

    def record(self, tool: str, data: dict) -> None:
        if tool in EPISODES:
            self.store.add_episode(EPISODES[tool].format(**data))

    def question(self, items: list) -> str:
        """Ask before saving. Returns "" when everything is already stored."""
        current = self.store.preferences()
        parts = []
        for key, value in items:
            old = current.get(key)
            if old and old["value"].lower() == value.lower():
                continue
            if key.startswith("note:"):
                parts.append(f"Should I remember this note: {value}?")
            elif old:
                parts.append(f"Should I update your {extract.label(key)} from {old['value']} to {value}?")
            else:
                parts.append(f"Should I remember that your {extract.label(key)} is {value}?")
        return " ".join(parts) + " Reply yes or no." if parts else ""

    def save(self, items: list) -> str:
        for key, value in items:
            self.store.save_preference(key, value)
        return "Saved. " + " ".join(f"Your {extract.label(k)}: {v}." for k, v in items)

    def describe(self) -> str:
        """A truthful answer to "What do you remember about me?"."""
        preferences, episodes = self.store.preferences(), self.store.episodes()
        if not preferences and not episodes:
            lines = ["I have no saved preferences or past requests for you."]
        else:
            lines = ["Preferences you asked me to keep:" if preferences else "No saved preferences."]
            lines += [f"- {extract.label(k)}: {r['value']} (saved {r['saved_on']})" for k, r in preferences.items()]
            if episodes:
                lines.append("Past requests:")
                lines += [f"- {r['saved_on']}: {r['value']}" for r in episodes]
        lines.append("I also keep today's conversation so it can continue after a restart. Bookings and "
                     "tickets are kept by the booking system. Say \"forget everything\" to clear my memory.")
        return "\n".join(lines)

    def forget(self, target: str) -> str:
        removed = self.store.forget(target)
        if target == "all":
            return ("I have deleted everything I remembered about you, including today's conversation. "
                    "Your bookings and tickets are unchanged.")
        if not removed:
            return "I had nothing saved matching that. I have also cleared today's conversation."
        return f"I have forgotten your {', '.join(removed)} and cleared today's conversation."


__all__ = ["LongTermMemory", "Memory", "budget", "extract", "redact", "shortterm"]
