"""Runs tools: validation, confirmation gate, duplicate protection, logging, fault injection."""
import json
import sqlite3
import time

from db import transaction
from tools.base import ToolContext, ToolError, ToolResult, validate_args
from tools.office import TOOLS


class ToolRegistry:
    def __init__(self, log, faults: dict = None, retries: int = 1, retry_wait: float = 0.5):
        self.retries = retries
        self.retry_wait = retry_wait
        self.tools = {tool.name: tool for tool in TOOLS}
        self.log = log
        # {tool_name: remaining failures}; used to test recovery from back-end errors.
        self.faults = dict(faults or {})

    def describe(self, conn, compact: bool = False) -> str:
        """Tool list and room list for the prompt. compact=True is the shorter form (Task 5(b))."""
        lines = []
        for tool in self.tools.values():
            if compact:
                names = ", ".join(
                    name + ("" if p.required else "?") + (f"={'|'.join(p.choices)}" if p.choices else "")
                    for name, p in tool.params.items())
                lines.append(f"- {tool.name}({names}): {tool.description.split('. ')[0].rstrip('.')}")
                continue
            params = "; ".join(
                f"{name} ({'required' if p.required else 'optional'}): {p.description}"
                + (f" [{', '.join(p.choices)}]" if p.choices else "")
                for name, p in tool.params.items()
            )
            lines.append(f"- {tool.name}: {tool.description} Arguments: {params or 'none'}")
        if compact:
            lines.append("Dates are YYYY-MM-DD, times HH:MM (24-hour). '?' marks an optional argument.")
        lines.append("\nRooms (use these IDs only):")
        lines += [f"- {r['room_id']} {r['name']}: holds {r['capacity']}; {r['features']}"
                  for r in conn.execute("SELECT * FROM rooms ORDER BY room_id")]
        return "\n".join(lines)

    def get(self, name: str):
        if name not in self.tools:
            raise ToolError("UNKNOWN_TOOL", f"There is no tool called {name!r}.")
        return self.tools[name]

    def prepare(self, name: str, args: dict, ctx: ToolContext) -> tuple:
        """Validate a change without making it. Returns (clean_args, confirmation_summary)."""
        try:
            tool = self.get(name)
            clean = validate_args(tool, args)
            preview = tool.check(ctx, **clean)
        except ToolError as error:
            self.log.write("tool_check", tool=name, args=args, ok=False, error=error.code,
                           message=error.message)
            raise
        summary = tool.summarize(clean, preview)
        self.log.write("tool_check", tool=name, args=clean, ok=True, summary=summary)
        return clean, summary

    def execute(self, name: str, args: dict, ctx: ToolContext, *,
                confirmed: bool = False, action_id: str = None) -> ToolResult:
        """Run a tool. A temporary failure is retried after a short wait; every attempt is logged."""
        for attempt in range(1, self.retries + 2):
            result = self._attempt(name, args, ctx, confirmed, action_id, attempt)
            if result.ok or not result.retryable or attempt > self.retries:
                break
            time.sleep(self.retry_wait)
        return result

    def _attempt(self, name, args, ctx, confirmed, action_id, attempt) -> ToolResult:
        started = time.perf_counter()
        try:
            tool = self.get(name)
            clean = validate_args(tool, args)
            if tool.writes:
                if not (confirmed and action_id):
                    raise ToolError("CONFIRMATION_REQUIRED", "The customer has not confirmed this change.")
                result = self._execute_write(tool, clean, ctx, action_id)
            else:
                self._maybe_fail(name)
                result = ToolResult(True, tool.run(ctx, **clean))
        except ToolError as error:
            result = ToolResult(False, error.data, error.code, error.message, error.retryable)
        except sqlite3.Error as error:
            result = ToolResult(False, {}, "DATABASE_ERROR", f"The database failed: {error}", True)
        self.log.write(
            "tool_call", tool=name, attempt=attempt, args=args, confirmed=confirmed, action_id=action_id,
            ok=result.ok, error=result.error_code, message=result.message, result=result.data,
            replayed=result.replayed, latency_ms=int((time.perf_counter() - started) * 1000),
        )
        return result

    def completed_action(self, ctx: ToolContext, action_id: str):
        row = ctx.conn.execute(
            "SELECT result_json FROM executed_actions WHERE action_id = ?", (action_id,)
        ).fetchone()
        return json.loads(row["result_json"]) if row else None

    def _execute_write(self, tool, args, ctx, action_id) -> ToolResult:
        # The change and its action record are committed together, or not at all.
        with transaction(ctx.conn):
            stored = self.completed_action(ctx, action_id)
            if stored is not None:
                return ToolResult(True, stored, replayed=True)
            self._maybe_fail(tool.name)
            data = tool.run(ctx, **args)
            ctx.conn.execute("INSERT INTO executed_actions VALUES (?,?,?)",
                             (action_id, tool.name, json.dumps(data)))
        return ToolResult(True, data)

    def _maybe_fail(self, name: str) -> None:
        if self.faults.get(name, 0) > 0:
            self.faults[name] -= 1
            raise ToolError("TOOL_UNAVAILABLE", f"The {name} service did not respond.", retryable=True)
