"""Fixes for failures seen in the first full lab run."""
import io
import json
import urllib.error
from unittest import mock

import prompting
from agent import grounding
from agent.conversation import single_request
from llm import LLMError, OllamaClient
from tests.helpers import SLOT, ServiceMateTest, final, tool_step

TOOLS = ("book_room", "cancel_booking", "list_my_bookings")


def decision(action, tool=None, message="", **args):
    return json.dumps({"action": action, "tool": tool, "args": args, "message": message})


class RepairTests(ServiceMateTest):
    def parse(self, raw):
        return prompting.parse(raw, TOOLS, ("list_my_bookings",))

    def test_tool_call_written_as_a_reply(self):
        for raw in (decision("ask_user", "list_my_bookings"),
                    decision("final", "cancel_booking", "Are you sure?", booking_id="B1005")):
            with self.subTest(raw=raw):
                self.assertEqual(self.parse(raw).action, "tool")

    def test_real_questions_and_answers_stay_replies(self):
        self.assertEqual(self.parse(decision("ask_user", "book_room", "How many people?",
                                             room_id="R102")).action, "ask_user")
        self.assertEqual(self.parse(decision("final", "book_room", "Done, anything else?",
                                             room_id="R102")).action, "final")

    def test_missing_action(self):
        self.assertEqual(self.parse('{"intent": "out_of_scope", "message": "I cannot."}').action, "refuse")

    def test_self_confirmation_is_sent_back_once(self):
        asking = final("Please confirm you want Lotus for 4 people.", "ask_user")
        manager = self.manager([asking, tool_step("book_room", **SLOT)])
        reply = manager.handle("Book the Lotus room on the 16th for 4 people")
        self.assertIn("Reply yes to proceed", reply)
        self.assertEqual(len(self.events("self_confirmation")), 1)
        self.assertEqual(self.manager([asking, asking], customer="C002").handle("Book it for 4 people"),
                         asking["message"])


class FinishTests(ServiceMateTest):
    def test_single_request_needs_no_further_model_call(self):
        manager = self.manager([tool_step("book_room", **SLOT)])
        manager.handle("Book the Lotus room on the 16th from 09:00 to 10:00 for 4 people.")
        self.assertIn("is confirmed", manager.handle("yes"))
        self.assertEqual(len(self.llm.calls), 1)

    def test_several_asks_continue(self):
        for text in ("Book Lotus for 4 and report the tap", "Book Lotus for 4. Report the tap.",
                     "Cancel all my bookings", "Cancel B1001, report the tap"):
            with self.subTest(text=text):
                self.assertFalse(single_request(text))
        self.assertTrue(single_request("Move my booking B1003 to 2026-12-19."))

    def test_id_listed_in_an_earlier_reply_is_accepted(self):
        self.assertFalse(prompting.unsupported_values(
            "cancel_booking", {"booking_id": "B1001"}, "the one on the 14th", [], "- B1001: R102"))


class ServerErrorTests(ServiceMateTest):
    def client(self):
        return OllamaClient("m", "http://127.0.0.1:1", {})

    def test_http_500_is_retried_without_json_mode(self):
        sent = []

        def fake(request, timeout):
            sent.append(json.loads(request.data))
            if len(sent) == 1:
                raise urllib.error.HTTPError("u", 500, "x", {}, io.BytesIO(b"grammar failed"))
            return io.BytesIO(json.dumps({"message": {"content": "{}"}}).encode())

        with mock.patch("urllib.request.urlopen", fake):
            response = self.client().chat([{"role": "user", "content": "hi"}])
        self.assertIn("grammar failed", response.note)
        self.assertEqual(["format" in p for p in sent], [True, False])

    def test_second_failure_is_reported(self):
        def fake(request, timeout):
            raise urllib.error.HTTPError("u", 500, "x", {}, io.BytesIO(b"still broken"))

        with mock.patch("urllib.request.urlopen", fake), self.assertRaises(LLMError) as caught:
            self.client().chat([])
        self.assertIn("still broken", str(caught.exception))


class FalseAlarmTests(ServiceMateTest):
    def test_own_booking_and_size_phrasing_pass(self):
        rooms = {"R101": "Orchid", "R102": "Lotus"}
        for text in ("You have already booked R102 on 2026-12-16.",
                     "Unfortunately, R101 is not available for 20 people."):
            with self.subTest(text=text):
                self.assertEqual(grounding.check(text, [], rooms), [])
