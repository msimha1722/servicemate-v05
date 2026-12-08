"""Our own ReAct loop: think -> act -> observe -> repeat, with stopping rules.

A task is a plain dictionary so it can be saved after every step and resumed
after a restart.
"""
import json
import re
import uuid
from dataclasses import dataclass
from typing import Optional

import prompting
import rules
from agent import grounding
from agent.receipts import unsupported_claims
from llm import LLMError
from memory import budget
from tools import ToolError
from tools.base import room_id_of

REJECTED_OUTPUT = ("INVALID_OUTPUT", "UNSUPPORTED_VALUE")
RETRY_ERRORS = (*REJECTED_OUTPUT, "SELF_CONFIRMATION")
ASKS_FOR_BOOKING_ID = re.compile(r"\b(?:booking|reservation)\s*(?:ID|number|reference)\b|"
                                 r"\bID of (?:the |your )?(?:booking|reservation)\b", re.IGNORECASE)
NO_SELF_CONFIRM = ("Do not ask the customer to confirm. If you have the details, use action tool: the "
                   "application asks for confirmation. If a detail is really missing, ask only for that.")

MISSING_HINT = ("If the customer already gave these details, or a tool can look them up, call the tool "
                "again with them. Ask the customer only for what is still unknown.")


@dataclass
class Outcome:
    message: str
    pending: Optional[dict] = None  # a change waiting for the customer's confirmation
    stop_reason: str = "reply"


def new_task(user_message: str, kind: str = "agent") -> dict:
    return {"kind": kind, "user_message": user_message, "observations": [], "steps": 0,
            "invalid": 0, "blocked": 0, "failed": [], "receipts": []}


def signature(tool: str, args: dict) -> str:
    return tool + " " + json.dumps(args, sort_keys=True, default=str).lower()


def record_observation(task: dict, decision_text: str, observation: dict) -> None:
    task["observations"].append({"decision": decision_text, "observation": observation})


def record_failure(task: dict, tool: str, args: dict) -> None:
    task["failed"].append(signature(tool, args))


def with_receipts(task: dict, message: str) -> str:
    lines = [r["text"] for r in task["receipts"]]
    return "\n".join(lines + ([message] if message else []))


class ReActAgent:
    def __init__(self, llm, registry, log, config):
        self.llm = llm
        self.registry = registry
        self.log = log
        self.config = config

    def _messages(self, task, ctx, history, memory_lines) -> list:
        """Build the prompt within the token budget and log what was cut."""
        base = {"session_date": ctx.session_date, "customer_id": ctx.customer_id,
                "tools": self.registry.describe(ctx.conn, self.config.compact_tools),
                "prompt_style": self.config.prompt_style, "user_message": task["user_message"]}
        fixed = sum(budget.estimate(m["content"]) for m in prompting.build_messages(
            {**base, "history": [], "memory": "", "observations": []}))
        history, memory_lines, observations, report = budget.fit(
            fixed, history, memory_lines, task["observations"], self.config.context_budget,
            self.config.budget_strategy)
        self.log.write("budget", step=task["steps"], **report)
        return prompting.build_messages(
            {**base, "history": history, "memory": "\n".join(memory_lines), "observations": observations})

    def run(self, task: dict, ctx, history: list, memory_lines: list, save) -> Outcome:
        while task["steps"] < self.config.max_steps:
            task["steps"] += 1
            messages = self._messages(task, ctx, history, memory_lines)
            last_error = task["observations"][-1]["observation"].get("error") if task["observations"] else None
            retrying = last_error in RETRY_ERRORS
            settings = {"temperature": self.config.retry_temperature} if retrying else {}
            try:
                response = self.llm.chat(messages, **settings)
            except LLMError as error:
                self.log.write("llm_error", step=task["steps"], error=str(error))
                return self._stop(task, "llm_error", "I cannot reach the language model right now, "
                                  "so I could not finish. No further changes were made.")
            self.log.write("llm_call", step=task["steps"], model=self.llm.model, messages=messages,
                           output=response.text, prompt_tokens=response.prompt_tokens,
                           completion_tokens=response.completion_tokens, retry=retrying,
                           temperature=settings.get("temperature", self.config.temperature),
                           latency_ms=response.latency_ms, note=response.note)
            try:
                tools = self.registry.tools
                decision = prompting.parse(
                    response.text, tuple(tools),
                    tuple(n for n, t in tools.items() if not any(p.required for p in t.params.values())))
            except prompting.ParseError as error:
                if error.empty_final and task["receipts"] and not self._failed_last(task):
                    # "final" with no text after a successful change: the receipt is the reply.
                    self.log.write("empty_final_accepted", step=task["steps"])
                    return Outcome(with_receipts(task, ""), stop_reason="final")
                task["invalid"] += 1
                self.log.write("invalid_output", step=task["steps"], reason=str(error))
                if task["invalid"] > self.config.max_invalid_outputs:
                    return self._stop(task, "invalid_output", "Nothing else was changed." if task["receipts"]
                                      else "I could not understand how to continue. No further changes "
                                           "were made. Please rephrase your request.")
                record_observation(task, response.text, {
                    "ok": False, "error": "INVALID_OUTPUT", "message": str(error)})
                save()
                continue
            self.log.write("decision", step=task["steps"], intent=decision.intent, action=decision.action,
                           tool=decision.tool, missing=decision.missing, repairs=decision.repairs)

            if decision.action == "tool":
                given = " ".join([m["content"] for m in history if m["role"] != "assistant"]
                                 + [task["user_message"], *memory_lines])
                shown = " ".join(m["content"] for m in history if m["role"] == "assistant")
                problems = prompting.unsupported_values(decision.tool, decision.args, given,
                                                        task["observations"], shown)
                if problems:
                    task["invalid"] += 1
                    self.log.write("output_check_failed", step=task["steps"], tool=decision.tool,
                                   problems=problems)
                    if task["invalid"] > self.config.max_invalid_outputs:
                        return self._stop(task, "unsupported_value", "I need one more detail before I can "
                                          "do that. " + " ".join(problems) + " Please tell me.")
                    record_observation(task, response.text, {
                        "ok": False, "error": "UNSUPPORTED_VALUE",
                        "message": " ".join(problems) + " Look it up with a tool or ask the customer."})
                    save()
                    continue
            wanted = prompting.only_room(task["user_message"])
            if (wanted and decision.tool in ("book_room", "reschedule_booking") and decision.args.get("room_id")
                    and room_id_of(decision.args["room_id"]) != room_id_of(wanted)):
                task["blocked"] += 1
                self.log.write("room_not_asked", step=task["steps"], wanted=wanted, args=decision.args)
                if task["blocked"] >= self.config.max_blocked_repeats:
                    return self._stop(task, "room_not_asked", f"You asked only for {wanted}, so I have not "
                                      "booked another room. Please tell me how you would like to continue.")
                record_observation(task, response.text, {
                    "ok": False, "error": "ROOM_NOT_ASKED",
                    "message": f"The customer accepts only {wanted}. Do not choose another room: explain "
                               f"why {wanted} cannot be used."})
                save()
                continue
            # 3. A booking ID can be looked up, so the code does it instead of asking the customer.
            if (decision.action == "ask_user" and ASKS_FOR_BOOKING_ID.search(decision.message)
                    and not any("bookings" in s["observation"] for s in task["observations"])):
                result = self.registry.execute("list_my_bookings", {}, ctx)
                if result.ok:
                    self.log.write("looked_up_for_model", step=task["steps"])
                    record_observation(
                        task, json.dumps({"action": "tool", "tool": "list_my_bookings", "args": {}}),
                        {**result.as_observation(),
                         "next": "Find the booking in this list and act on it. Do not ask for an ID."})
                    save()
                    continue
            if (decision.action != "tool" and not task["receipts"] and not task.get("reasked")
                    and prompting.SELF_CONFIRM.search(decision.message)):
                task["reasked"] = True  # once per task; a second such reply is shown to the customer
                self.log.write("self_confirmation", step=task["steps"], message=decision.message)
                record_observation(task, response.text, {
                    "ok": False, "error": "SELF_CONFIRMATION", "message": NO_SELF_CONFIRM})
                save()
                continue
            if last_error in REJECTED_OUTPUT:
                self.log.write("recovered", step=task["steps"])

            if decision.action != "tool":
                return self._reply(task, decision, ctx)

            outcome = self._act(task, ctx, decision, response.text)
            if outcome is not None:
                return outcome
            save()
        return self._stop(task, "max_steps", "I could not complete this within my step limit. "
                          "Anything not listed as done has not been changed.")

    def _act(self, task, ctx, decision, raw) -> Optional[Outcome]:
        """Perform one tool step. Returns an Outcome when the loop must pause or stop."""
        if signature(decision.tool, decision.args) in task["failed"]:
            task["blocked"] += 1
            self.log.write("repeat_blocked", step=task["steps"], tool=decision.tool, args=decision.args)
            if task["blocked"] >= self.config.max_blocked_repeats:
                return self._stop(task, "repeated_call", "I could not complete this: the same step kept "
                                  "failing. " + self._last_error(task))
            record_observation(task, raw, {
                "ok": False, "error": "REPEATED_CALL",
                "message": "This exact call already failed. Try a different step or tell the customer."})
            return None
        try:
            tool = self.registry.get(decision.tool)
            if tool.writes:
                args, summary = self.registry.prepare(decision.tool, decision.args, ctx)
                pending = {"action_id": uuid.uuid4().hex, "tool": tool.name, "args": args,
                           "requested": decision.args, "summary": summary, "decision": raw}
                question = f"Please confirm: {summary}\nReply yes to proceed or no to cancel."
                return Outcome(with_receipts(task, question), pending, "confirmation")
        except ToolError as error:
            record_failure(task, decision.tool, decision.args)
            observation = {"ok": False, "error": error.code, "message": error.message, **error.data}
            if error.code == "MISSING_ARGUMENT":
                observation["hint"] = MISSING_HINT
            record_observation(task, raw, observation)
            return None
        result = self.registry.execute(decision.tool, decision.args, ctx)
        observation = result.as_observation()
        if not result.ok:
            record_failure(task, decision.tool, decision.args)
            if result.error_code == "MISSING_ARGUMENT":
                observation["hint"] = MISSING_HINT
        record_observation(task, raw, observation)
        return None

    def _reply(self, task, decision, ctx) -> Outcome:
        message = decision.message
        completed = {r["tool"] for r in task["receipts"]}
        claims = unsupported_claims(message, completed)
        if claims:
            self.log.write("false_claim_blocked", claimed=claims, original=message)
            message = "I have not made that change. " + self._last_error(task)
        else:
            message = self._grounded(task, message, ctx)
        return Outcome(with_receipts(task, message), stop_reason=decision.action)

    def _grounded(self, task, message: str, ctx) -> str:
        """Always checked and logged; replaced only when the check is switched on."""
        table = ctx.conn.execute("SELECT room_id, name, capacity FROM rooms ORDER BY room_id").fetchall()
        rooms = {r["room_id"]: r["name"] for r in table}
        own = {r["room_id"] for r in ctx.conn.execute(
            "SELECT room_id FROM bookings WHERE customer_id = ? AND status = 'confirmed' AND date >= ?",
            (ctx.customer_id, ctx.session_date.isoformat()))}
        problems = grounding.check(message, task["observations"], rooms, own)
        self.log.write("grounding", ok=not problems, problems=problems, applied=self.config.grounding,
                       original=message)
        if not problems or not self.config.grounding:
            return message
        return grounding.correction(problems, task["observations"], rooms,
                                    {r["room_id"]: r["capacity"] for r in table},
                                    rules.describe(ctx.session_date))

    def _stop(self, task, reason: str, message: str) -> Outcome:
        self.log.write("loop_stopped", reason=reason, steps=task["steps"])
        return Outcome(with_receipts(task, message.strip()), stop_reason=reason)

    @staticmethod
    def _failed_last(task) -> bool:
        """Whether the latest real step failed (rejected model outputs are not steps)."""
        for item in reversed(task["observations"]):
            if item["observation"].get("error") not in RETRY_ERRORS:
                return not item["observation"].get("ok")
        return False

    @staticmethod
    def _last_error(task) -> str:
        for item in reversed(task["observations"]):
            observation = item["observation"]
            if not observation.get("ok") and observation.get("error") not in (
                    "REPEATED_CALL", "ROOM_NOT_ASKED", *RETRY_ERRORS):
                return "Reason: " + observation.get("message", observation.get("error", ""))
        return "Please tell me how you would like to continue."
