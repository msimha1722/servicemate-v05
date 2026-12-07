from datetime import date

import rules
from agent.conversation import ConversationManager
from llm import ScriptedClient
from tests.helpers import SLOT, ServiceMateTest
from tools import ToolContext, ToolError

BEFORE, EFFECTIVE = date(2026, 12, 9), date(2026, 12, 10)
LONG = {**SLOT, "end_time": "12:00"}  # three hours


class RuleVersionTests(ServiceMateTest):
    def fee(self, meeting, session, action="cancel_booking"):
        return rules.evaluate(action, {"date": meeting}, session)

    def test_day_before_and_effective_day(self):
        self.assertEqual((self.fee("2026-12-10", BEFORE).fee, self.fee("2026-12-10", BEFORE).version),
                         (0, "cancel-v1"))
        self.assertEqual((self.fee("2026-12-11", EFFECTIVE).fee, self.fee("2026-12-11", EFFECTIVE).version),
                         (200, "cancel-v2"))

    def test_new_rule_is_free_when_cancelled_early(self):
        self.assertEqual(self.fee("2026-12-12", EFFECTIVE).fee, 0)

    def test_move_is_charged_like_cancel(self):
        self.assertEqual(self.fee("2026-12-11", EFFECTIVE, "reschedule_booking").fee, 200)

    def test_booked_before_the_change_cancelled_after(self):
        ctx = ToolContext(self.conn, "C001", date(2026, 12, 13))  # B1001 was booked on 1 December
        result = self.registry.execute("cancel_booking", {"booking_id": "B1001"}, ctx,
                                       confirmed=True, action_id="r1")
        self.assertEqual((result.data["fee"], result.data["rule_version"]), (200, "cancel-v2"))

    def test_booking_length_follows_session_date(self):
        self.registry.prepare("book_room", LONG, ToolContext(self.conn, "C001", BEFORE))
        with self.assertRaises(ToolError) as caught:
            self.registry.prepare("book_room", LONG, ToolContext(self.conn, "C001", EFFECTIVE))
        self.assertEqual(caught.exception.code, "RULE_REFUSED")

    def test_rule_question_needs_no_model(self):
        old = self.manager([], day=BEFORE).handle("What is the cancellation fee?")
        new = self.manager([], day=EFFECTIVE).handle("What is the cancellation fee?")
        self.assertIn("is free", old)
        self.assertIn("Rs 200", new)

    def test_confirmation_is_asked_again_when_the_fee_changes(self):
        # Asked on the 9th (free), answered after a restart on the 13th (Rs 200).
        first = self.manager([], day=BEFORE)
        self.assertIn("Fee: Rs 0", first.handle("cancel booking B1001"))
        later = ConversationManager("C001", date(2026, 12, 13), self.conn, ScriptedClient([]),
                                    self.registry, self.log, self.config)
        reply = later.handle("yes")
        self.assertIn("terms have changed", reply)
        self.assertEqual(self.count(where="status='cancelled'"), 0)
        self.assertIn("Fee: Rs 200", later.handle("yes"))
        self.assertEqual(self.count(where="booking_id='B1001' AND fee=200"), 1)
