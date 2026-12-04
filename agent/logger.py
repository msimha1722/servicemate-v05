"""Append-only JSON Lines log. Every LLM call and tool call is one line."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import memory


class EventLog:
    def __init__(self, path, run_id: str = None, echo=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id or uuid.uuid4().hex[:8]
        self.context = {}
        self.echo = echo

    def bind(self, **context) -> None:
        """Fields added to every following record (customer, date, conversation, case)."""
        self.context.update(context)

    def write(self, event: str, **fields) -> dict:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "run_id": self.run_id,
            "event": event,
            **self.context,
            **_redact(fields),
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        if self.echo:
            self.echo(record)
        return record


def _redact(value):
    if isinstance(value, str):
        return memory.redact(value)
    if isinstance(value, dict):
        return {key: _redact(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    return value


def read_log(path) -> list:
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]
