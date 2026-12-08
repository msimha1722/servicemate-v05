"""Fixes for failures seen in the third full lab run."""
from dataclasses import replace

import prompting
from tests.helpers import SLOT, ServiceMateTest, final, tool_step

TOOLS = ("book_room", "list_my_bookings")
REQUEST = "Book the Lotus room on the 16th from 09:00 to 10:00 for 4 people"


def marked_as_tool(message, **extra):
    return {"thought": "t", "action": "tool", "tool": None, "args": {}, "message": message, **extra}


class Run3FixTests(ServiceMateTest):
    def setUp(self):
        super().setUp()
        self.config = replace(self.config, finish_after_change=False)  # so the model is asked again

    def book(self, *after):
        manager = self.manager([tool_step("book_room", **SLOT), *after])
        manager.handle(REQUEST)
        return manager.handle("yes")

    def test_reply_marked_as_tool_is_shown(self):
        reply = self.book(marked_as_tool("Your room is booked."))
        self.assertTrue(reply.startswith("Done: booking B1005"))
        self.assertTrue(reply.endswith("Your room is booked."))
        self.assertEqual(self.events("invalid_output"), [])

    def test_kind_of_reply_is_taken_from_the_text(self):
        for message, intent, action in (("How many people?", "other", "ask_user"),
                                        ("I need the booking ID.", "ask_user", "ask_user"),
                                        ("I cannot order food.", "out_of_scope", "refuse"),
                                        ("All done.", "final", "final")):
            with self.subTest(message=message):
                raw = ('{"action": "tool", "tool": null, "intent": "%s", "message": "%s"}' % (intent, message))
                decision = prompting.parse(raw, TOOLS)
                self.assertEqual((decision.action, decision.repairs), (action, ["reply_marked_as_tool"]))

    def test_tool_call_with_arguments_but_no_name_is_still_rejected(self):
        with self.assertRaises(prompting.ParseError):
            prompting.parse('{"action": "tool", "tool": null, "args": {"date": "x"}, "message": "ok"}', TOOLS)

    def test_false_claim_marked_as_tool_is_still_blocked(self):
        manager = self.manager([marked_as_tool("I have cancelled your booking.")])
        self.assertIn("I have not made that change", manager.handle("Please sort out my booking"))

    def test_empty_final_after_a_change_ends_with_the_receipt(self):
        reply = self.book({"action": "final"})
        self.assertEqual(reply, "Done: booking B1005 is confirmed for R102 on 2026-12-16 09:00-10:00.")
        self.assertEqual(len(self.llm.calls), 2)

    def test_unusable_replies_after_a_change_show_no_error_text(self):
        reply = self.book("not json", "not json", "not json")
        self.assertTrue(reply.startswith("Done: booking B1005"))
        self.assertTrue(reply.endswith("Nothing else was changed."))
        self.assertNotIn("rephrase", reply)

    def test_unusable_replies_with_no_change_still_say_so(self):
        manager = self.manager(["not json"] * 3)
        self.assertIn("Please rephrase", manager.handle("Please sort out my booking"))

    def test_empty_final_with_no_change_is_rejected(self):
        manager = self.manager([{"action": "final"}, final("Which date?", "ask_user")])
        self.assertEqual(manager.handle("Please sort out my booking"), "Which date?")
        self.assertEqual(len(self.events("invalid_output")), 1)
