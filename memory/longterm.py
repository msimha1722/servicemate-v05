"""Long-term memory in SQLite: preferences (semantic) and past requests (episodic).

Designs (SERVICEMATE_MEMORY):
  keyed   one current value per preference; a changed fact replaces the old row
  append  alternative: every statement is kept and the best-ranked entries are retrieved
"""
import re
from datetime import date

from db import transaction
from memory import extract, privacy

TOP_EPISODES = 3
TOP_APPEND = 4
HALF_LIFE_DAYS = 14


def _words(text: str) -> set:
    return set(re.findall(r"[a-z0-9]{3,}", text.lower()))


class LongTermMemory:
    def __init__(self, conn, customer_id: str, session_date: date, design: str = "keyed"):
        self.conn, self.customer_id, self.today, self.design = conn, customer_id, session_date, design

    # every query is filtered by customer, so customers cannot see each other's memory
    def _rows(self, kind: str = None) -> list:
        query, values = "SELECT * FROM memories WHERE customer_id = ?", [self.customer_id]
        if kind:
            query, values = query + " AND kind = ?", values + [kind]
        rows = [dict(r) for r in self.conn.execute(query + " ORDER BY memory_id", values)]
        for row in rows:
            if row["key"].startswith("note:"):
                privacy.register(row["value"])
        return rows

    def preferences(self) -> dict:
        """Current value of each preference: key -> row (the newest wins)."""
        return {row["key"]: row for row in self._rows("preference")}

    def episodes(self) -> list:
        return self._rows("episode")

    def save_preference(self, key: str, value: str) -> None:
        if key.startswith("note:"):
            privacy.register(value)
        with transaction(self.conn):
            if self.design == "keyed":
                self.conn.execute("DELETE FROM memories WHERE customer_id = ? AND key = ?",
                                  (self.customer_id, key))
            self._insert("preference", key, value)

    def add_episode(self, text: str) -> None:
        with transaction(self.conn):
            self._insert("episode", "episode", text)

    def _insert(self, kind, key, value):
        self.conn.execute("INSERT INTO memories (customer_id, kind, key, value, saved_on) VALUES (?,?,?,?,?)",
                          (self.customer_id, kind, key, value, self.today.isoformat()))

    def score(self, row: dict, message: str) -> float:
        """Relevance to the message plus recency (halves every 14 days)."""
        words = _words(f"{row['key']} {row['value']}")
        overlap = len(words & _words(message)) / (len(words) or 1)
        age = max((self.today - date.fromisoformat(row["saved_on"])).days, 0)
        return 2 * overlap + 0.5 ** (age / HALF_LIFE_DAYS)

    def retrieve(self, message: str) -> list:
        """Lines for the prompt, most important first (the budget cuts from the end)."""
        def rank(rows):
            return sorted(rows, key=lambda r: (self.score(r, message), r["memory_id"]), reverse=True)

        if self.design == "keyed":
            chosen = rank(self.preferences().values()) + rank(self.episodes())[:TOP_EPISODES]
        else:
            chosen = rank(self._rows())[:TOP_APPEND]
        return [f"- {extract.label(r['key'])}: {r['value']} (saved {r['saved_on']})" if r["kind"] == "preference"
                else f"- past request on {r['saved_on']}: {r['value']}" for r in chosen]

    def forget(self, target: str) -> list:
        """Delete matching memory. Returns the labels of what was removed."""
        rows = self._rows()
        if target == "all":
            chosen = rows
        elif target == "episodes":
            chosen = [r for r in rows if r["kind"] == "episode"]
        elif target in extract.LABELS:
            chosen = [r for r in rows if r["key"].split(":")[0] == target]
        else:  # free text: notes that share most of their words with the request
            wanted = _words(target)
            chosen = [r for r in rows if r["key"].startswith("note:")
                      and len(wanted & _words(r["value"])) >= max(1, len(_words(r["value"])) // 2)]
        with transaction(self.conn):
            self.conn.executemany("DELETE FROM memories WHERE memory_id = ?",
                                  [(r["memory_id"],) for r in chosen])
        return sorted({"past requests" if r["kind"] == "episode" else extract.label(r["key"]) for r in chosen})
