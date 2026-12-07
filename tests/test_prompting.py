from datetime import date

import prompting
from tests.helpers import SLOT, ServiceMateTest, final, tool_step


def context(style):
    return {"session_date": date(2026, 12, 5), "customer_id": "C001", "tools": "TOOLS", "history": [],
            "memory": "likes {tools}", "user_message": "hi", "observations": [], "prompt_style": style}


class PromptTests(ServiceMateTest):
    def test_every_style_fills_its_placeholders(self):
        for style in prompting.STYLES:
            with self.subTest(style=style):
                system = prompting.build_messages(context(style))[0]["content"]
                self.assertIn("2026-12-05 (Saturday)", system)
                self.assertIn("likes {tools}", system)  # stored text is not expanded
                self.assertNotIn("{session_date}", system)

    def test_compact_tool_list_is_shorter(self):
        full, compact = self.registry.describe(self.conn), self.registry.describe(self.conn, compact=True)
        self.assertLess(len(compact), 0.7 * len(full))
        self.assertIn("book_room(room_id, date, start_time, end_time, attendees)", compact)


class ParserTests(ServiceMateTest):
    def test_local_repairs(self):
        wrapped = 'Sure:\n```json\n{"action": "final", "message": "ok",}\n```'
        self.assertEqual(prompting.parse(wrapped).repairs, ["removed_trailing_comma"])
        slip = prompting.parse('{"action": "list_my_bookings", "args": {}}', ("list_my_bookings",))
        self.assertEqual((slip.action, slip.tool), ("tool", "list_my_bookings"))

    def test_bad_outputs_are_rejected(self):
        for raw in ("nonsense", "[1]", '{"action": "dance"}', '{"action": "final", "message": " "}'):
            with self.subTest(raw=raw), self.assertRaises(prompting.ParseError):
                prompting.parse(raw)


class ValueCheckTests(ServiceMateTest):
    def problems(self, tool, args, given, observations=()):
        return prompting.unsupported_values(tool, args, given, list(observations))

    def test_invented_head_count_and_id(self):
        self.assertTrue(self.problems("book_room", {"attendees": 10}, "Lotus on 2026-12-10 at 10:00"))
        self.assertTrue(self.problems("cancel_booking", {"booking_id": "B1003"}, "cancel it"))

    def test_book_me_a_room_does_not_mean_one_person(self):
        self.assertTrue(self.problems("book_room", {"attendees": 1}, "book me a room"))
        self.assertFalse(self.problems("book_room", {"attendees": 1}, "a room, only me"))

    def test_values_from_customer_or_tool_are_accepted(self):
        self.assertFalse(self.problems("book_room", {"attendees": 5}, "a room for five"))
        seen = [{"observation": {"ok": True, "bookings": [{"booking_id": "B1003", "attendees": 3}]}}]
        self.assertFalse(self.problems("reschedule_booking", {"booking_id": "B1003", "attendees": 3},
                                       "move it", seen))

    def test_invented_value_is_not_booked_and_the_model_is_told(self):
        manager = self.manager([tool_step("book_room", **SLOT), final("How many people?", "ask_user")])
        self.assertEqual(manager.handle("Book the Lotus room on the 16th"), "How many people?")
        self.assertEqual(self.count(), 4)
        self.assertIn("UNSUPPORTED_VALUE", self.llm.calls[1][-1]["content"])
        self.assertEqual(len(self.events("recovered")), 1)

    def test_gives_up_honestly_after_repeated_invention(self):
        step = tool_step("book_room", **SLOT)
        reply = self.manager([step, step, step]).handle("Book the Lotus room on the 16th")
        self.assertIn("need one more detail", reply)
        self.assertEqual(self.count(), 4)
