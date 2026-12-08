"""Fixes for failures seen in the second full lab run."""
from dataclasses import replace
from datetime import date

import prompting
from agent import grounding
from tests.helpers import SLOT, ServiceMateTest, final, tool_step
from tools.base import room_id_of

ROOMS = {"R101": "Orchid", "R102": "Lotus"}


class Run2FixTests(ServiceMateTest):
    def test_true_statement_about_own_booking_is_kept(self):
        text = "Room R102 is already booked for 4 people on 2026-12-16."
        self.assertEqual(grounding.check(text, [], ROOMS, {"R102"}), [])
        self.assertTrue(grounding.check(text, [], ROOMS))  # someone else: still flagged
        manager = self.manager([final(text)])  # C001 already holds a booking in R102
        self.assertEqual(manager.handle("Book Lotus again"), text)

    def test_default_prompt_has_no_choice_syntax(self):
        system = prompting.build_messages({"session_date": date(2026, 12, 5), "customer_id": "C001",
                                           "tools": "", "history": [], "memory": "", "user_message": "x",
                                           "observations": []})[0]["content"]
        self.assertNotIn('" | "', system)

    def test_copied_choice_list_is_repaired(self):
        raw = '{"intent": "cancel" | "ticket", "action": "tool", "tool": "list_my_bookings", "args": {}}'
        decision = prompting.parse(raw)
        self.assertEqual((decision.intent, decision.repairs), ("cancel", ["kept_first_choice"]))

    def test_booking_id_is_looked_up_instead_of_asked(self):
        ask = final("Could you give me the ID of the booking you want to move?", "ask_user")
        manager = self.manager([ask, tool_step("reschedule_booking", booking_id="B1003", start_time="16:00",
                                               end_time="17:00")])
        reply = manager.handle("Shift my booking on 2026-12-18 to 16:00-17:00")
        self.assertIn("Move booking B1003", reply)
        self.assertEqual(len(self.events("looked_up_for_model")), 1)

    def test_room_name_is_accepted_as_room_id(self):
        for text in ("R301 Cedar", "Cedar (R301)", "cedar", "Cedar room"):
            with self.subTest(text=text):
                self.assertEqual(room_id_of(text), "R301")
        self.assertEqual(room_id_of("R101 Cedar"), "R101 Cedar")  # contradiction: left to be refused
        self.registry.prepare("book_room", {**SLOT, "room_id": "Lotus"}, self.context())

    def test_own_improvement_can_be_switched_off(self):
        self.config = replace(self.config, finish_after_change=False)
        manager = self.manager([tool_step("book_room", **SLOT), final("Anything else?")])
        manager.handle("Book the Lotus room on the 16th from 09:00 to 10:00 for 4 people")
        self.assertIn("Anything else?", manager.handle("yes"))
        self.assertEqual(len(self.llm.calls), 2)

    def test_only_one_room_is_respected(self):
        self.assertEqual(prompting.only_room("Only room R101 will do."), "R101")
        self.assertEqual(prompting.only_room("for nine people, only Orchid please"), "Orchid")
        self.assertIsNone(prompting.only_room("I only need Lotus until 11"))
        other = tool_step("book_room", **{**SLOT, "room_id": "R201", "attendees": 9})
        manager = self.manager([other, final("Orchid is too small.")])
        reply = manager.handle("Reserve it for 9 people, only Orchid please")
        self.assertEqual(reply, "Orchid is too small.")
        self.assertEqual(len(self.events("room_not_asked")), 1)
        self.assertEqual(self.count(), 4)
