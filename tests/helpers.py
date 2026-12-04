import tempfile
import unittest
from datetime import date
from pathlib import Path

from agent.conversation import ConversationManager
from agent.logger import EventLog, read_log
from config import load_config
from db import init_db
from llm import ScriptedClient
from tools import ToolContext, ToolRegistry

TODAY = date(2026, 12, 5)


def tool_step(tool, **args):
    return {"thought": "t", "action": "tool", "tool": tool, "args": args, "message": ""}


def final(message, action="final"):
    return {"thought": "t", "action": action, "tool": None, "args": {}, "message": message}


SLOT = {"room_id": "R102", "date": "2026-12-16", "start_time": "09:00", "end_time": "10:00", "attendees": 4}


class ServiceMateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.config = load_config(db_path=root / "t.db", log_path=root / "t.jsonl")
        self.conn = init_db(self.config.db_path)
        self.addCleanup(self.conn.close)
        self.log = EventLog(self.config.log_path)
        self.registry = ToolRegistry(self.log)

    def context(self, customer="C001"):
        return ToolContext(self.conn, customer, TODAY)

    def manager(self, replies, customer="C001", day=TODAY):
        self.llm = ScriptedClient(replies)
        return ConversationManager(customer, day, self.conn, self.llm, self.registry, self.log, self.config)

    def count(self, table="bookings", where="1=1"):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]

    def events(self, name):
        return [r for r in read_log(self.config.log_path) if r["event"] == name]
