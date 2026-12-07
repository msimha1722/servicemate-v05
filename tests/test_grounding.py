from dataclasses import replace

from agent import grounding
from tests.helpers import SLOT, ServiceMateTest, final, tool_step

ROOMS = {"R101": "Orchid", "R102": "Lotus", "R201": "Banyan", "R301": "Cedar"}
ASK = "Book room R101 on the 16th 09:00 to 10:00 for 20 people"
TOO_MANY = tool_step("book_room", **{**SLOT, "room_id": "R101", "attendees": 20})
SMALL = [{"observation": {"ok": False, "error": "OVER_CAPACITY", "message": "R101 holds 4 people, not 20."}}]


class GroundingTests(ServiceMateTest):
    def test_wrong_reason_is_replaced(self):
        reply = self.manager([TOO_MANY, final("Sorry, R101 is not available.")]).handle(ASK)
        self.assertIn("too small: it holds 4", reply)
        self.assertEqual(self.events("grounding")[0]["problems"], [["wrong_reason", "R101"]])

    def test_switched_off_it_only_records(self):
        self.config = replace(self.config, grounding=False)
        reply = self.manager([TOO_MANY, final("Sorry, R101 is not available.")]).handle(ASK)
        self.assertEqual(reply, "Sorry, R101 is not available.")
        self.assertFalse(self.events("grounding")[0]["ok"])

    def test_correct_replies_pass(self):
        for text in ("R101 is too small for 20 people. Cedar (R301) is free.",
                     "R101 is not available because it only holds 4."):
            with self.subTest(text=text):
                self.assertEqual(grounding.check(text, SMALL, ROOMS), [])

    def test_invented_room_and_fee(self):
        self.assertEqual(grounding.check("Try R103.", [], ROOMS), [("unknown_room", "R103")])
        self.assertEqual(grounding.check("The fee is Rs 500.", [], ROOMS), [("unsupported_fee", "500")])
        seen = [{"observation": {"ok": True, "late_cancellation_fee_rs": 200}}]
        self.assertEqual(grounding.check("The fee is Rs 200.", seen, ROOMS), [])
