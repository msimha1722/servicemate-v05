"""SQLite storage for the office facilities desk."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from db.seed import seed

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY, name TEXT NOT NULL, team TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rooms (
    room_id TEXT PRIMARY KEY, name TEXT NOT NULL, capacity INTEGER NOT NULL,
    floor INTEGER NOT NULL, features TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bookings (
    booking_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers,
    room_id TEXT NOT NULL REFERENCES rooms, date TEXT NOT NULL,
    start_time TEXT NOT NULL, end_time TEXT NOT NULL, attendees INTEGER NOT NULL,
    status TEXT NOT NULL, created_on TEXT NOT NULL, cancelled_on TEXT,
    fee INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers,
    location TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL,
    status TEXT NOT NULL, created_on TEXT NOT NULL);
-- One row per executed change, so a replayed action cannot change data twice.
CREATE TABLE IF NOT EXISTS executed_actions (
    action_id TEXT PRIMARY KEY, tool TEXT NOT NULL, result_json TEXT NOT NULL);
-- Saved agent state, so an interrupted task can continue after a restart.
CREATE TABLE IF NOT EXISTS checkpoints (
    customer_id TEXT PRIMARY KEY, state_json TEXT NOT NULL);
-- Long-term memory: preferences the customer agreed to, and past requests.
CREATE TABLE IF NOT EXISTS memories (
    memory_id INTEGER PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers,
    kind TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, saved_on TEXT NOT NULL);
"""


def connect(path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA secure_delete = ON")  # forgotten facts are overwritten in the file
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection):
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def init_db(path, reset: bool = False) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if reset and path.exists():
        path.unlink()
    is_new = not path.exists()
    conn = connect(path)
    conn.executescript(SCHEMA)
    if is_new:
        with transaction(conn):
            seed(conn)
    return conn
