from datetime import date

from agent.conversation import ConversationManager
from llm import LLMError, ScriptedClient
from tests.helpers import SLOT, TODAY, ServiceMateTest, final, tool_step

ASK = "Please book the Lotus room on the 16th for 4 people"


class ConfirmationTests(ServiceMateTest):
    def test_booking_waits_for_yes(self):
        manager = self.manager([tool_step("book_room", **SLOT), final("All set.")])
        reply = manager.handle(ASK)
        self.assertIn("Please confirm", reply)
        self.assertEqual(self.count(), 4)
        reply = manager.handle("yes")
        self.assertIn("booking B1005 is confirmed", reply)
        self.assertEqual(self.count(), 5)

    def test_no_means_no_change(self):
        manager = self.manager([tool_step("book_room", **SLOT)])
        manager.handle(ASK)
        manager.handle("no")
        self.assertEqual(self.count(), 4)

    def test_unclear_answer_asks_again(self):
        manager = self.manager([tool_step("book_room", **SLOT)])
        manager.handle(ASK)
        self.assertIn("yes or no", manager.handle("hmm"))
        self.assertEqual(self.count(), 4)


class LoopTests(ServiceMateTest):
    def test_dependent_tool_calls(self):
        manager = self.manager([
            tool_step("check_room_availability", date="2026-12-16", start_time="09:00", end_time="10:00"),
            tool_step("book_room", **SLOT), final("Anything else?")])
        manager.handle("Find a room for 4 and book it")
        manager.handle("yes")
        self.assertEqual(self.count(), 5)
        self.assertEqual(len(self.llm.calls), 3)

    def test_identical_failed_call_is_blocked(self):
        bad = tool_step("get_ticket_status", ticket_id="T9999")
        manager = self.manager([bad, bad, bad])
        reply = manager.handle("What happened to my report T9999?")
        self.assertIn("could not complete", reply)
        self.assertEqual(len(self.events("tool_call")), 1)
        self.assertEqual(len(self.events("repeat_blocked")), 2)

    def test_step_limit(self):
        steps = [tool_step("check_room_availability", date=f"2026-12-{d}", start_time="09:00",
                           end_time="10:00") for d in range(10, 20)]
        reply = self.manager(steps).handle("Check lots of days")
        self.assertIn("step limit", reply)
        self.assertEqual(len(self.llm.calls), self.config.max_steps)

    def test_invalid_output_recovers(self):
        manager = self.manager(["not json", final("How can I help?")])
        self.assertEqual(manager.handle("something odd"), "How can I help?")

    def test_false_success_claim_is_replaced(self):
        manager = self.manager([final("I have booked the room for you.")])
        reply = manager.handle(ASK)
        self.assertIn("I have not made that change", reply)
        self.assertEqual(self.count(), 4)

    def test_temporary_failure_is_retried_once(self):
        self.registry.faults = {"book_room": 1}
        manager = self.manager([tool_step("book_room", **SLOT), final("Anything else?")])
        manager.handle(ASK)
        self.assertIn("is confirmed", manager.handle("yes"))
        self.assertEqual(self.count(), 5)
        self.assertEqual([e["ok"] for e in self.events("tool_call")], [False, True])

    def test_permanent_failure_never_claims_success(self):
        self.registry.faults = {"book_room": 10}
        manager = self.manager([tool_step("book_room", **SLOT),
                                final("The room has been booked.")])
        manager.handle(ASK)
        reply = manager.handle("yes")
        self.assertIn("I have not made that change", reply)
        self.assertEqual(self.count(), 4)
        self.assertEqual(len(self.events("tool_call")), 2)  # one try and one retry, no more

    def test_model_outage(self):
        reply = self.manager([LLMError("down")]).handle(ASK)
        self.assertIn("cannot reach", reply)


class FixTests(ServiceMateTest):
    def test_missing_details_hint_reaches_the_model(self):
        manager = self.manager([tool_step("raise_maintenance_ticket"), final("Which problem?")])
        manager.handle("Report a broken chair in R101")
        self.assertIn("already gave these details", self.llm.calls[1][-1]["content"])

    def test_move_with_one_confirmation(self):
        manager = self.manager([tool_step("reschedule_booking", booking_id="B1003", date="2026-12-19"),
                                final("Your booking has been moved. I have booked the new slot.")])
        self.assertIn("for 3 people to R101 on 2026-12-19", manager.handle("Move booking B1003 to the 19th"))
        reply = manager.handle("yes")
        self.assertIn("was moved", reply)
        self.assertNotIn("I have not made that change", reply)

    def test_unsupported_move_claim_is_replaced(self):
        reply = self.manager([final("I have moved your booking.")]).handle("Move booking B1003")
        self.assertIn("I have not made that change", reply)


class RouterTests(ServiceMateTest):
    def test_faq_and_list_need_no_model(self):
        manager = self.manager([])
        manager.handle("hello")
        self.assertIn("B1001", manager.handle("show my bookings"))
        self.assertEqual(self.llm.calls, [])

    def test_cancel_workflow(self):
        manager = self.manager([])
        manager.handle("cancel booking B1001")
        manager.handle("yes")
        self.assertEqual(self.count(where="booking_id='B1001' AND status='cancelled'"), 1)


class RestartTests(ServiceMateTest):
    def restart(self, replies, day=TODAY):
        self.llm = ScriptedClient(replies)
        return ConversationManager("C001", day, self.conn, self.llm, self.registry, self.log, self.config)

    def test_pending_confirmation_survives_restart(self):
        self.manager([tool_step("book_room", **SLOT)]).handle(ASK)
        manager = self.restart([final("Done.")], day=date(2026, 12, 6))
        self.assertIn("Nothing has been changed yet", manager.startup_notice())
        manager.handle("yes")
        self.assertEqual(self.count(), 5)

    def test_crash_after_write_does_not_repeat_change(self):
        first = self.manager([tool_step("book_room", **SLOT)])
        first.handle(ASK)
        pending = first.state["pending"]
        # The change is committed, then the program dies before saving its state.
        self.registry.execute("book_room", pending["args"], first.ctx, confirmed=True,
                              action_id=pending["action_id"])
        manager = self.restart([final("Nothing else to do.")])
        self.assertIn("was not repeated", manager.startup_notice())
        manager.handle("resume")
        self.assertEqual(self.count(), 5)

    def test_interrupted_loop_resumes(self):
        class Crash(BaseException):
            pass
        first = self.manager([
            tool_step("check_room_availability", date="2026-12-16", start_time="09:00", end_time="10:00"),
            Crash()])
        with self.assertRaises(Crash):
            first.handle("Find a room for 4 and book it")
        manager = self.restart([tool_step("book_room", **SLOT), final("Done.")])
        self.assertIn("interrupted", manager.startup_notice())
        self.assertIn("Please confirm", manager.handle("resume"))
        self.assertEqual(len(self.llm.calls), 1)
