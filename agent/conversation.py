"""Conversation manager: routing, confirmation, saved state and restart."""
import json
import os
import re
import uuid
from datetime import date

import memory
from agent.react import (Outcome, ReActAgent, new_task, record_failure, record_observation,
                         with_receipts)
from agent.receipts import receipt
from agent.router import format_workflow_result, route
from db import transaction
from tools import ToolContext, ToolError

YES = {"yes", "y", "yes please", "confirm", "confirmed", "go ahead", "yes go ahead", "ok confirm", "resume"}
NO = {"no", "n", "no thanks", "don't", "do not", "stop", "abort", "drop it"}


def answer_type(message: str) -> str:
    text = re.sub(r"[^a-z' ]", "", message.lower()).strip()
    if text in YES:
        return "yes"
    if text in NO:
        return "no"
    return "other"


class ConversationManager:
    def __init__(self, customer_id: str, session_date: date, conn, llm, registry, log, config,
                 crash_after_write: bool = False):
        if not conn.execute("SELECT 1 FROM customers WHERE customer_id = ?", (customer_id,)).fetchone():
            raise ValueError(f"Unknown customer {customer_id}")
        self.ctx = ToolContext(conn, customer_id, session_date)
        self.registry = registry
        self.log = log
        self.agent = ReActAgent(llm, registry, log, config)
        self.crash_after_write = crash_after_write
        self.state = self._load()
        self.log.bind(customer_id=customer_id, session_date=session_date.isoformat(),
                      conversation_id=self.state["conversation_id"])

    # ---- saved state -------------------------------------------------------------
    def _load(self) -> dict:
        row = self.ctx.conn.execute("SELECT state_json FROM checkpoints WHERE customer_id = ?",
                                    (self.ctx.customer_id,)).fetchone()
        saved = json.loads(row["state_json"]) if row else {}
        if saved.get("session_date") == self.ctx.session_date.isoformat():
            return saved
        # A new date starts a new conversation; unfinished work is carried over.
        return {"conversation_id": uuid.uuid4().hex[:8],
                "session_date": self.ctx.session_date.isoformat(), "history": [],
                "task": saved.get("task"), "pending": saved.get("pending")}

    def save(self) -> None:
        with transaction(self.ctx.conn):
            self.ctx.conn.execute(
                "INSERT INTO checkpoints VALUES (?,?) ON CONFLICT(customer_id)"
                " DO UPDATE SET state_json = excluded.state_json",
                (self.ctx.customer_id, json.dumps(self.state)))

    def startup_notice(self) -> str:
        """Tell the customer about work that was interrupted. Never repeats a finished change."""
        pending, task = self.state["pending"], self.state["task"]
        if pending:
            done = self.registry.completed_action(self.ctx, pending["action_id"])
            if done is None:
                self.log.write("restored", kind="confirmation", tool=pending["tool"])
                return (f"Before the restart you were asked to confirm: {pending['summary']}\n"
                        "Nothing has been changed yet. Reply yes to proceed or no to cancel.")
            self.log.write("restored", kind="completed_action", tool=pending["tool"])
            self._add_receipt(pending, done)
            self.state["pending"] = None
            text = receipt(pending["tool"], done) + " This was completed before the restart and was not repeated."
            if task and task["kind"] == "agent":
                self.save()
                return text + "\nReply resume to finish the rest of your request, or no to stop here."
            self.state["task"] = None
            self.save()
            return text
        if task:
            self.log.write("restored", kind="task", steps=task["steps"])
            return (f"I was interrupted while working on: \"{task['user_message']}\".\n"
                    "Reply resume to continue, or no to drop it.")
        return ""

    # ---- turns ---------------------------------------------------------------------
    def handle(self, message: str) -> str:
        self.log.write("user_message", text=message)
        if self.state["pending"]:
            reply = self._handle_confirmation(message)
        elif self.state["task"] and answer_type(message) != "other":
            if answer_type(message) == "yes":
                reply = self._continue(message)
            else:
                reply = with_receipts(self.state["task"], "Okay, I have stopped that request.")
                self.state["task"] = None
        else:
            self.state["task"] = None
            reply = self._new_request(message)
        self.state["history"] += [{"role": "user", "content": message},
                                  {"role": "assistant", "content": reply}]
        self.save()
        memory.update(self.ctx.customer_id, self.ctx.session_date,
                      {"user": message, "assistant": reply})
        self.log.write("reply", text=reply, awaiting_confirmation=bool(self.state["pending"]))
        return reply

    def _new_request(self, message: str) -> str:
        chosen = route(message, self.ctx.session_date)
        self.log.write("route", kind=chosen.kind, tool=chosen.tool)
        if chosen.kind == "faq":
            return chosen.answer
        if chosen.kind == "workflow":
            return self._workflow(message, chosen)
        self.state["task"] = new_task(message)
        return self._continue(message)

    def _workflow(self, message, chosen) -> str:
        tool = self.registry.get(chosen.tool)
        if not tool.writes:
            result = self.registry.execute(tool.name, chosen.args, self.ctx)
            return format_workflow_result(tool.name, result.data) if result.ok else result.message
        try:
            args, summary = self.registry.prepare(tool.name, chosen.args, self.ctx)
        except ToolError as error:
            return error.message
        self.state["task"] = new_task(message, kind="workflow")
        self.state["pending"] = {"action_id": uuid.uuid4().hex, "tool": tool.name, "args": args,
                                 "summary": summary, "decision": ""}
        return f"Please confirm: {summary}\nReply yes to proceed or no to cancel."

    def _continue(self, message: str) -> str:
        task = self.state["task"]
        history = memory.trim_history(self.state["history"])
        memory_text = memory.load(self.ctx.customer_id, self.ctx.session_date, task["user_message"])
        self.save()
        outcome: Outcome = self.agent.run(task, self.ctx, history, memory_text, self.save)
        self.state["pending"] = outcome.pending
        if outcome.pending is None:
            self.state["task"] = None
        return outcome.message

    def _handle_confirmation(self, message: str) -> str:
        pending, task = self.state["pending"], self.state["task"]
        choice = answer_type(message)
        if choice == "other":
            if len(message.split()) <= 3:
                return f"I still need a yes or no: {pending['summary']}"
            self.log.write("confirmation", decision="superseded", tool=pending["tool"])
            self.state["pending"] = self.state["task"] = None
            return "I did not make the pending change.\n" + self._new_request(message)
        self.log.write("confirmation", decision=choice, tool=pending["tool"],
                       action_id=pending["action_id"])
        if choice == "no":
            self.state["pending"] = self.state["task"] = None
            return with_receipts(task, "Okay, I did not make that change.")
        changed = self._terms_changed(pending)
        if changed:
            return changed

        result = self.registry.execute(pending["tool"], pending["args"], self.ctx,
                                       confirmed=True, action_id=pending["action_id"])
        if self.crash_after_write and result.ok:
            os._exit(75)  # simulate a crash after the change but before state is saved
        self.state["pending"] = None
        if result.ok:
            self._add_receipt(pending, result.data)
        else:
            record_failure(task, pending["tool"], pending.get("requested", pending["args"]))
            record_observation(task, pending["decision"], result.as_observation())
        if task["kind"] == "agent":
            return self._continue(message)
        self.state["task"] = None
        if result.ok:
            return with_receipts(task, "")
        return f"That did not work, so nothing was changed. {result.message}"

    def _terms_changed(self, pending: dict) -> str:
        """A confirmation covers only what the customer was shown. If the rules now give a different
        fee or wording (for example after a restart on a later date), ask again."""
        if self.registry.completed_action(self.ctx, pending["action_id"]) is not None:
            return ""
        try:
            args, summary = self.registry.prepare(pending["tool"], pending["args"], self.ctx)
        except ToolError:
            return ""  # execute() will refuse it and report why
        if summary == pending["summary"]:
            return ""
        self.log.write("terms_changed", tool=pending["tool"], before=pending["summary"], after=summary)
        pending.update(args=args, summary=summary)
        return ("The terms have changed since I asked, so nothing was changed yet.\n"
                f"Please confirm: {summary}\nReply yes to proceed or no to cancel.")

    def _add_receipt(self, pending: dict, data: dict) -> None:
        task = self.state["task"]
        task["failed"].clear()  # the data changed, so an earlier failed call may now work
        task["receipts"].append({"tool": pending["tool"], "text": receipt(pending["tool"], data)})
        record_observation(task, pending["decision"], {"ok": True, "confirmed_by_customer": True, **data})
