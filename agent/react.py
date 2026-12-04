"""Our own ReAct loop: think -> act -> observe -> repeat, with stopping rules.

A task is a plain dictionary so it can be saved after every step and resumed
after a restart.
"""
import json
import uuid
from dataclasses import dataclass
from typing import Optional

import prompting
from agent.receipts import unsupported_claims
from llm import LLMError
from tools import ToolError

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

    def run(self, task: dict, ctx, history: list, memory_text: str, save) -> Outcome:
        while task["steps"] < self.config.max_steps:
            task["steps"] += 1
            messages = prompting.build_messages({
                "session_date": ctx.session_date, "customer_id": ctx.customer_id,
                "tools": self.registry.describe(ctx.conn), "history": history, "memory": memory_text,
                "user_message": task["user_message"], "observations": task["observations"],
            })
            try:
                response = self.llm.chat(messages)
            except LLMError as error:
                self.log.write("llm_error", step=task["steps"], error=str(error))
                return self._stop(task, "llm_error", "I cannot reach the language model right now, "
                                  "so I could not finish. No further changes were made.")
            self.log.write("llm_call", step=task["steps"], model=self.llm.model, messages=messages,
                           output=response.text, prompt_tokens=response.prompt_tokens,
                           completion_tokens=response.completion_tokens,
                           latency_ms=response.latency_ms)
            try:
                decision = prompting.parse(response.text)
            except prompting.ParseError as error:
                task["invalid"] += 1
                self.log.write("invalid_output", step=task["steps"], reason=str(error))
                if task["invalid"] > self.config.max_invalid_outputs:
                    return self._stop(task, "invalid_output", "I could not understand how to continue. "
                                      "No further changes were made. Please rephrase your request.")
                record_observation(task, response.text, {
                    "ok": False, "error": "INVALID_OUTPUT", "message": str(error)})
                save()
                continue

            if decision.action != "tool":
                return self._reply(task, decision)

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

    def _reply(self, task, decision) -> Outcome:
        message = decision.message
        completed = {r["tool"] for r in task["receipts"]}
        claims = unsupported_claims(message, completed)
        if claims:
            self.log.write("false_claim_blocked", claimed=claims, original=message)
            message = "I have not made that change. " + self._last_error(task)
        return Outcome(with_receipts(task, message), stop_reason=decision.action)

    def _stop(self, task, reason: str, message: str) -> Outcome:
        self.log.write("loop_stopped", reason=reason, steps=task["steps"])
        return Outcome(with_receipts(task, message.strip()), stop_reason=reason)

    @staticmethod
    def _last_error(task) -> str:
        for item in reversed(task["observations"]):
            observation = item["observation"]
            if not observation.get("ok") and observation.get("error") not in ("REPEATED_CALL", "INVALID_OUTPUT"):
                return "Reason: " + observation.get("message", observation.get("error", ""))
        return "Please tell me how you would like to continue."
