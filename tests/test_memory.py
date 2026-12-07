from dataclasses import replace
from datetime import date

from memory import LongTermMemory, budget, extract, privacy, shortterm
from tests.helpers import SLOT, ServiceMateTest, final, tool_step

DAY1, DAY2, DAY3 = date(2026, 12, 5), date(2026, 12, 7), date(2026, 12, 9)


class ConsentTests(ServiceMateTest):
    def stored(self, customer="C001"):
        return [(r["key"], r["value"]) for r in self.conn.execute(
            "SELECT * FROM memories WHERE customer_id = ? AND kind = 'preference'", (customer,))]

    def tell(self, text, answer="yes", day=DAY1):
        manager = self.manager([], day=day)
        question = manager.handle(text)
        manager.handle(answer)
        return question

    def test_asks_before_saving_and_respects_no(self):
        self.assertIn("Should I remember", self.tell("I prefer the Lotus room.", "no"))
        self.assertEqual(self.stored(), [])
        self.tell("I prefer the Lotus room.")
        self.assertEqual(self.stored(), [("preferred_room", "R102 (Lotus)")])

    def test_changed_fact_replaces_the_old_one_on_a_later_day(self):
        self.tell("My team has 6 people")
        self.assertIn("from 6 to 9", self.tell("My team now has 9 people", day=DAY2))
        self.assertEqual(self.stored(), [("team_size", "9")])

    def test_what_do_you_remember_after_a_restart(self):
        self.tell("I prefer afternoons")
        reply = self.manager([], day=DAY3).handle("What do you remember about me?")
        self.assertIn("preferred time: afternoon", reply)

    def test_customers_are_separate(self):
        self.tell("Remember that I need wheelchair access")
        reply = self.manager([], customer="C002").handle("What do you remember about me?")
        self.assertNotIn("wheelchair", reply)

    def test_forget_removes_it_everywhere(self):
        self.tell("Remember that I need wheelchair access")
        self.manager([], day=DAY1).handle("Forget that I need wheelchair access")
        self.assertEqual(self.stored(), [])
        dump = "\n".join(self.conn.iterdump())
        self.assertNotIn("wheelchair", dump)
        self.assertNotIn("wheelchair", self.config.db_path.read_bytes().decode("latin-1"))
        self.assertNotIn("wheelchair", self.manager([], day=DAY2).handle("What do you remember about me?"))

    def test_notes_are_not_written_to_the_log(self):
        # privacy._SENSITIVE is emptied before each session, as after a fresh program start
        for day, replies, messages in (
                (DAY1, [], ["Remember that I need wheelchair access", "yes"]),
                (DAY2, [final("Noted.")], ["What do you remember about me?", "anything for my visit"]),
                (DAY3, [], ["Forget that I need wheelchair access"])):
            privacy._SENSITIVE.clear()
            manager = self.manager(replies, day=day)
            for message in messages:
                manager.handle(message)
        self.assertNotIn("wheelchair", self.config.log_path.read_text())

    def test_memory_reaches_the_prompt_in_a_new_session(self):
        self.tell("My team has 6 people")
        manager = self.manager([tool_step("book_room", **{**SLOT, "attendees": 6}), final("ok")], day=DAY2)
        self.assertIn("Please confirm", manager.handle("Book Lotus on the 16th 09:00 to 10:00 for my team"))
        self.assertIn("team size: 6", self.llm.calls[0][0]["content"])

    def test_past_requests_are_remembered(self):
        manager = self.manager([tool_step("book_room", **SLOT), final("ok")])
        manager.handle("Book Lotus for 4 people")
        manager.handle("yes")
        self.assertIn("booked R102", self.manager([], day=DAY2).handle("What do you remember about me?"))

    def test_preference_inside_a_request_is_asked_after_the_change(self):
        manager = self.manager([tool_step("book_room", **SLOT), final("Anything else?")])
        reply = manager.handle("I prefer the Lotus room, so book it on the 16th for 4 people")
        self.assertNotIn("Should I remember", reply)
        self.assertIn("Should I remember", manager.handle("yes"))
        manager.handle("yes")
        self.assertEqual(self.stored(), [("preferred_room", "R102 (Lotus)")])

    def test_questions_about_remembering_are_not_saved(self):
        for text in ("Is it still open? I do not remember the ticket number.",
                     "Can you remember what I booked?", "Do you remember the room?"):
            with self.subTest(text=text):
                self.assertEqual(extract.preferences(text), [])
        self.assertTrue(extract.preferences("Please remember that I need a ramp"))

    def test_cancel_wording_is_not_a_forget_request(self):
        self.assertIsNone(extract.forget_target("remove my team meeting on Friday"))
        self.assertIsNone(extract.forget_target("forget my meeting tomorrow"))
        self.assertIsNone(extract.forget_target("remove my booking B1001"))
        self.assertIsNone(extract.forget_target("forget it"))
        self.assertEqual(extract.forget_target("Forget my team size"), "team_size")
        self.assertEqual(extract.forget_target("forget everything about me"), "all")


class DesignTests(ServiceMateTest):
    def store(self, design, day):
        return LongTermMemory(self.conn, "C001", day, design)

    def test_keyed_keeps_one_value_and_append_keeps_the_stale_one(self):
        for design, expected in (("keyed", 1), ("append", 2)):
            with self.subTest(design=design):
                self.conn.execute("DELETE FROM memories")
                self.store(design, DAY1).save_preference("team_size", "6")
                self.store(design, DAY2).save_preference("team_size", "9")
                lines = self.store(design, DAY3).retrieve("book for my team")
                self.assertEqual(sum("team size" in line for line in lines), expected)
                self.assertIn("9", lines[0])  # the newer value is ranked first

    def test_short_term_strategies(self):
        history = [{"role": "user", "content": "A room on 2026-12-16 for 4 people"},
                   {"role": "assistant", "content": "What time?"}]
        history += [{"role": "user", "content": "hello"}, {"role": "assistant", "content": "hi"}] * 5
        self.assertNotIn("2026-12-16", str(shortterm.window(history, 4)))
        self.assertIn("2026-12-16", str(shortterm.summary(history, 4)))

    def test_budget_cuts_history_first(self):
        history = [{"role": "user", "content": "x" * 400}] * 6
        kept, lines, _, report = budget.fit(500, history, ["- team size: 6"], [], 800)
        self.assertTrue(report["total"] <= 800 and len(kept) < 6 and lines)
        kept, lines, _, report = budget.fit(500, history, ["- team size: 6"], [], 800, "proportional")
        self.assertEqual(report["strategy"], "proportional")
        self.assertLessEqual(report["total"], 800)

    def test_budget_condenses_old_results_before_dropping_history(self):
        history = [{"role": "user", "content": "x" * 100}]
        results = [{"decision": "", "observation": {"ok": True, "text": "y" * 800}}] * 2
        kept, _, observations, report = budget.fit(500, history, [], results, 900)
        self.assertEqual((len(kept), report["cut"]["observations_condensed"]), (1, 1))
        self.assertIn("text", observations[-1]["observation"])  # the latest result stays whole

    def test_loop_logs_the_budget(self):
        self.config = replace(self.config, context_budget=100)
        self.manager([final("ok")]).handle("something")
        self.assertTrue(self.events("budget")[0]["over_budget"])
