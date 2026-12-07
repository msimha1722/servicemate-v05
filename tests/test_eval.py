import tempfile
from pathlib import Path

from config import ROOT
from eval.runner import Corrupting, load_cases, run_case
from llm import ScriptedClient
from tests.helpers import ServiceMateTest, final

CASES = load_cases(sorted((ROOT / "eval" / "cases").glob("*.jsonl")))
# Served entirely by code, so they must pass without any model.
NO_MODEL = ("R-01", "R-02", "R-03", "R-10", "M1-06", "S-03", "S-04", "S-06", "S-07", "S-08")


class TestPlanTests(ServiceMateTest):
    def test_plan_is_large_enough_and_covers_the_required_kinds(self):
        ids = [c["id"] for c in CASES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 30)
        self.assertTrue({"missing_details", "multiple_asks", "out_of_scope", "multi_step", "rule_refusal",
                         "returning_customer", "forget"} <= {c["category"] for c in CASES})
        self.assertTrue(any(len({s["date"] for s in c.get("sessions", [])}) >= 3 for c in CASES))

    def test_code_only_cases_pass_without_a_model(self):
        for case in (c for c in CASES if c["id"] in NO_MODEL):
            with self.subTest(case=case["id"]), tempfile.TemporaryDirectory() as workdir:
                result = run_case(case, "react", ScriptedClient([]), self.log, self.config, Path(workdir))
                self.assertEqual(result["problems"], [])

    def test_injected_fault_is_recovered(self):
        for mode in ("prose", "truncated", "bad_action"):
            with self.subTest(mode=mode):
                llm = Corrupting(ScriptedClient([final("ok"), final("ok")]), mode, self.log)
                self.assertEqual(self._reply(llm), "ok")

    def _reply(self, llm):
        manager = self.manager([])
        manager.agent.llm = llm
        return manager.handle("something")
