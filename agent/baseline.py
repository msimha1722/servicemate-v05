"""Baseline for Task 3(c): plan once, then execute, without observing results.

One model call produces every tool call up front. The code runs them in order and
stops at the first failure. It uses the same tools, checks and confirmation gate.
"""
import json
import uuid

from llm import LLMError
from tools import ToolContext, ToolError
from agent.conversation import answer_type
from agent.receipts import receipt
from agent.router import format_workflow_result

PROMPT = """You are ServiceMate, the assistant of an office facilities desk.
Today is {session_date}. You are helping customer {customer_id}.

Tools:
{tools}

Plan all tool calls now; you will not see any results. Reply with one JSON object:
{{"calls": [{{"tool": "name", "args": {{}}}}], "message": "text for the customer if no call is needed"}}
Use an empty "calls" list to ask for a missing detail or to refuse an out-of-scope request.
Never guess a date, time, room or ID.
"""


class BaselineManager:
    def __init__(self, customer_id, session_date, conn, llm, registry, log, config):
        self.ctx = ToolContext(conn, customer_id, session_date)
        self.llm, self.registry, self.log = llm, registry, log
        self.history = []
        self.pending = None
        log.bind(customer_id=customer_id, session_date=session_date.isoformat(),
                 conversation_id=uuid.uuid4().hex[:8])

    @property
    def awaiting_confirmation(self) -> bool:
        return self.pending is not None

    def handle(self, message: str) -> str:
        self.log.write("user_message", text=message)
        if self.pending is not None:
            calls, self.pending = self.pending, None
            choice = answer_type(message)
            self.log.write("confirmation", decision=choice)
            reply = self._run(calls) if choice == "yes" else "Okay, I did not make any change."
        else:
            reply = self._plan(message)
        self.history += [{"role": "user", "content": message}, {"role": "assistant", "content": reply}]
        self.log.write("reply", text=reply, awaiting_confirmation=self.awaiting_confirmation)
        return reply

    def _plan(self, message: str) -> str:
        system = PROMPT.format(session_date=f"{self.ctx.session_date} ({self.ctx.session_date:%A})",
                               customer_id=self.ctx.customer_id, tools=self.registry.describe(self.ctx.conn))
        messages = [{"role": "system", "content": system}, *self.history[-8:],
                    {"role": "user", "content": message}]
        try:
            response = self.llm.chat(messages)
        except LLMError as error:
            self.log.write("llm_error", error=str(error))
            return "I cannot reach the language model right now. Nothing was changed."
        self.log.write("llm_call", step=1, model=self.llm.model, messages=messages, output=response.text,
                       prompt_tokens=response.prompt_tokens,
                       completion_tokens=response.completion_tokens, latency_ms=response.latency_ms)
        try:
            plan = json.loads(response.text)
            calls = [(c["tool"], c.get("args") or {}) for c in plan.get("calls") or []]
        except (ValueError, KeyError, TypeError, AttributeError):
            self.log.write("invalid_output", reason="unreadable plan")
            return "I could not understand the request. Nothing was changed."
        if not calls:
            return str(plan.get("message") or "Could you give me more details?")
        writes = []
        for name, args in calls:
            if name in self.registry.tools and self.registry.tools[name].writes:
                writes.append(f"- {name} {json.dumps(args)}")
        if writes:
            self.pending = calls
            return "Please confirm these changes:\n" + "\n".join(writes)
        return self._run(calls)

    def _run(self, calls: list) -> str:
        lines = []
        for name, args in calls:
            try:
                writes = self.registry.get(name).writes
            except ToolError as error:
                lines.append(error.message)
                break
            result = self.registry.execute(name, args, self.ctx, confirmed=writes,
                                           action_id=uuid.uuid4().hex if writes else None)
            if not result.ok:
                lines.append(f"I stopped: {result.message}")
                break
            if writes:
                lines.append(receipt(name, result.data))
            elif name == "check_room_availability":
                rooms = ", ".join(r["room_id"] for r in result.data["available_rooms"]) or "none"
                lines.append(f"Free rooms: {rooms}.")
            else:
                lines.append(format_workflow_result(name, result.data))
        return "\n".join(lines)
