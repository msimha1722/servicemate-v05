"""Business rules with versions that change on a given date ("Changing rules", V05).

The rules are data (policy.json). The version in force is chosen by the SESSION date,
not by when a booking was made or when the meeting takes place.
"""
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

POLICY = json.loads(Path(__file__).with_name("policy.json").read_text(encoding="utf-8"))


@dataclass
class RuleDecision:
    allowed: bool
    fee: int
    reason: str
    version: str


def active(rule: str, session_date: date) -> dict:
    """The newest version of a rule whose effective date is not after the session date."""
    versions = sorted(POLICY[rule], key=lambda v: v["effective_from"])
    started = [v for v in versions if v["effective_from"] <= session_date.isoformat()]
    return started[-1] if started else versions[0]


def _minutes(clock: str) -> int:
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)


def _label(version: dict) -> str:
    return f"rule {version['version']}, in force from {version['effective_from']}"


def _hours(minutes: int) -> str:
    return f"{minutes / 60:g} hours"


def evaluate(action: str, record: dict, session_date: date) -> RuleDecision:
    """Decide whether an action is allowed on the session date, and what it costs.

    record is the booking: `date` for cancel and move, `start_time` and `end_time` for a new slot.
    """
    if action in ("cancel_booking", "reschedule_booking"):
        # Moving is charged like cancelling, so a late booking cannot be moved to dodge the fee.
        rule = active("cancellation", session_date)
        days_ahead = (date.fromisoformat(record["date"]) - session_date).days
        what = "Cancellation" if action == "cancel_booking" else "Moving"
        if not rule["late_fee"]:
            return RuleDecision(True, 0, f"{what} is free ({_label(rule)}).", rule["version"])
        window = f"{rule['late_within_days']} day or less before the meeting"
        if days_ahead <= rule["late_within_days"]:
            return RuleDecision(True, rule["late_fee"],
                                f"{what} costs Rs {rule['late_fee']} {window} ({_label(rule)}).",
                                rule["version"])
        return RuleDecision(True, 0, f"{what} is free until {window} ({_label(rule)}).", rule["version"])
    if action == "book_room":
        rule = active("booking_length", session_date)
        length = _minutes(record["end_time"]) - _minutes(record["start_time"])
        limit = f"A booking can be at most {_hours(rule['max_minutes'])} ({_label(rule)})."
        return RuleDecision(length <= rule["max_minutes"], 0, limit, rule["version"])
    return RuleDecision(True, 0, "No rule applies.", "none")


def current_rules(session_date: date) -> dict:
    """Facts about the rules in force, for the rules tool and fixed answers."""
    cancel, length = active("cancellation", session_date), active("booking_length", session_date)
    return {"as_of": session_date.isoformat(),
            "late_cancellation_fee_rs": cancel["late_fee"],
            "late_means_days_before": cancel["late_within_days"],
            "max_booking_hours": length["max_minutes"] / 60,
            "cancellation_rule_version": cancel["version"],
            "length_rule_version": length["version"]}


def describe(session_date: date) -> str:
    cancel, length = active("cancellation", session_date), active("booking_length", session_date)
    if cancel["late_fee"]:
        fee = (f"Cancelling or moving a booking costs Rs {cancel['late_fee']} when it is "
               f"{cancel['late_within_days']} day or less before the meeting, and is free before that")
    else:
        fee = "Cancelling or moving a booking is free"
    return (f"As of {session_date.isoformat()}: {fee} ({_label(cancel)}). A booking can be at most "
            f"{_hours(length['max_minutes'])} ({_label(length)}).")
