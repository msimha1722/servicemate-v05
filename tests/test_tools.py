import sqlite3
from unittest import mock

from tests.helpers import SLOT, ServiceMateTest
from tools import ToolError


class ToolSafetyTests(ServiceMateTest):
    def test_change_without_confirmation_is_refused(self):
        result = self.registry.execute("book_room", SLOT, self.context())
        self.assertEqual(result.error_code, "CONFIRMATION_REQUIRED")
        self.assertEqual(self.count(), 4)

    def test_same_action_id_changes_data_once(self):
        first = self.registry.execute("book_room", SLOT, self.context(), confirmed=True, action_id="a1")
        again = self.registry.execute("book_room", SLOT, self.context(), confirmed=True, action_id="a1")
        self.assertTrue(first.ok and again.ok and again.replayed)
        self.assertEqual(first.data["booking_id"], again.data["booking_id"])
        self.assertEqual(self.count(), 5)

    def test_repeated_request_with_new_action_id_is_refused(self):
        self.registry.execute("book_room", SLOT, self.context(), confirmed=True, action_id="a1")
        again = self.registry.execute("book_room", SLOT, self.context(), confirmed=True, action_id="a2")
        self.assertEqual(again.error_code, "ALREADY_BOOKED")
        self.assertEqual(self.count(), 5)

    def test_cannot_cancel_another_customers_booking(self):
        with self.assertRaises(ToolError) as caught:
            self.registry.prepare("cancel_booking", {"booking_id": "B1002"}, self.context("C001"))
        self.assertEqual(caught.exception.code, "NOT_OWNER")

    def test_input_validation(self):
        cases = {
            "MISSING_ARGUMENT": {"room_id": "R102"},
            "INVALID_ARGUMENT": {**SLOT, "date": "16/12/2026"},
            "PAST_DATE": {**SLOT, "date": "2026-12-01"},
            "INVALID_SLOT": {**SLOT, "end_time": "08:30"},
            "OUTSIDE_HOURS": {**SLOT, "start_time": "07:00"},
            "OVER_CAPACITY": {**SLOT, "attendees": 20},
            "UNKNOWN_ROOM": {**SLOT, "room_id": "R999"},
        }
        for code, args in cases.items():
            with self.subTest(code=code), self.assertRaises(ToolError) as caught:
                self.registry.prepare("book_room", args, self.context())
            self.assertEqual(caught.exception.code, code)

    def test_model_cannot_choose_the_customer(self):
        result = self.registry.execute("list_my_bookings", {"customer_id": "C002"}, self.context())
        self.assertEqual(result.error_code, "INVALID_ARGUMENT")

    def test_conflict_offers_alternatives(self):
        with self.assertRaises(ToolError) as caught:
            self.registry.prepare("book_room", {**SLOT, "room_id": "R201", "date": "2026-12-14",
                                                "start_time": "10:30", "end_time": "11:30"}, self.context())
        self.assertEqual(caught.exception.code, "ROOM_UNAVAILABLE")
        self.assertIn("R301", [r["room_id"] for r in caught.exception.data["alternatives"]])

    def test_availability_says_why_a_room_is_excluded(self):
        result = self.registry.execute("check_room_availability", {
            "date": "2026-12-14", "start_time": "10:00", "end_time": "11:00", "attendees": 10}, self.context())
        reasons = {r["room_id"]: r["reason"] for r in result.data["excluded_rooms"]}
        self.assertEqual(reasons["R101"], "too small, holds 4")
        self.assertEqual(reasons["R201"], "already booked")

    def move(self, action_id="m1", **changes):
        return self.registry.execute("reschedule_booking", {"booking_id": "B1003", **changes},
                                     self.context(), confirmed=True, action_id=action_id)

    def booking(self, booking_id):
        return dict(self.conn.execute("SELECT * FROM bookings WHERE booking_id = ?", (booking_id,)).fetchone())

    def test_cancel_returns_booking_details(self):
        result = self.registry.execute("cancel_booking", {"booking_id": "B1003"}, self.context(),
                                       confirmed=True, action_id="c1")
        self.assertEqual((result.data["room_id"], result.data["date"], result.data["attendees"]),
                         ("R101", "2026-12-18", 3))

    def test_move_keeps_unchanged_details(self):
        result = self.move(date="2026-12-19")
        self.assertTrue(result.ok)
        new = self.booking(result.data["booking_id"])
        self.assertEqual((new["room_id"], new["date"], new["start_time"], new["attendees"], new["status"]),
                         ("R101", "2026-12-19", "15:00", 3, "confirmed"))
        self.assertEqual(self.booking("B1003")["status"], "cancelled")

    def test_refused_move_keeps_the_original(self):
        for changes, code in (({"attendees": 10}, "OVER_CAPACITY"),
                              ({"room_id": "R201", "date": "2026-12-14", "start_time": "10:00",
                                "end_time": "11:00"}, "ROOM_UNAVAILABLE"),
                              ({"date": "2026-12-18"}, "NO_CHANGE")):
            with self.subTest(code=code):
                self.assertEqual(self.move(action_id=code, **changes).error_code, code)
                self.assertEqual(self.booking("B1003")["status"], "confirmed")
                self.assertEqual(self.count(), 4)

    def test_move_is_all_or_nothing(self):
        with mock.patch("tools.office._insert_booking", side_effect=sqlite3.OperationalError("disk")):
            result = self.move(date="2026-12-19")
        self.assertEqual(result.error_code, "DATABASE_ERROR")
        self.assertEqual(self.booking("B1003")["status"], "confirmed")
        self.assertEqual(self.count(), 4)

    def test_move_may_overlap_its_own_old_slot(self):
        self.assertTrue(self.move(end_time="16:30").ok)

    def test_replayed_move_changes_data_once(self):
        self.move(date="2026-12-19")
        self.assertTrue(self.move(date="2026-12-19").replayed)
        self.assertEqual(self.count(), 5)

    def test_cannot_move_another_customers_booking(self):
        result = self.registry.execute("reschedule_booking", {"booking_id": "B1002", "date": "2026-12-19"},
                                       self.context(), confirmed=True, action_id="x")
        self.assertEqual(result.error_code, "NOT_OWNER")

    def test_prompt_lists_the_rooms(self):
        self.assertIn("R102 Lotus: holds 8", self.registry.describe(self.conn))

    def test_log_hides_names(self):
        self.log.write("user_message", text="I am Asha Rao, phone 9876543210")
        self.assertEqual(self.events("user_message")[0]["text"], "I am [NAME], phone [PHONE]")
        self.assertNotIn("Asha", self.config.log_path.read_text())
        self.assertNotIn("9876543210", self.config.log_path.read_text())
