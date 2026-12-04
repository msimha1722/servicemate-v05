"""PLACEHOLDER for Member 4 (the "Changing rules" challenge).

There is one fixed rule for now. Member 4 adds rule versions with effective dates
and picks the version valid on the session date.
"""
from dataclasses import dataclass


@dataclass
class RuleDecision:
    allowed: bool
    fee: int
    reason: str
    version: str


def evaluate(action: str, record: dict, session_date) -> RuleDecision:
    if action == "cancel_booking":
        return RuleDecision(True, 0, "Cancellation is free.", "placeholder")
    return RuleDecision(True, 0, "No rule applies.", "placeholder")
