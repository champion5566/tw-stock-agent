import unittest
from execution_supervisor import stop_gate

class StopGateTest(unittest.TestCase):
    def test_pr_not_done(self):
        q=[{"id":"a","stage":"PR","priority":1,"evidence":{"PR":"51"}}]
        self.assertFalse(stop_gate(q,[])["stop_allowed"])
        self.assertFalse(stop_gate(q,[{"id":"a","outcome":"PROGRESS"}])["stop_allowed"])
    def test_wait_does_not_skip_independent_work(self):
        q=[{"id":"a","stage":"OPEN","priority":1},{"id":"b","stage":"OPEN","priority":2}]
        a={"id":"a","action":"reproduce_and_patch","outcome":"EXTERNAL_BLOCKER","evidence":"provider unavailable","retry_condition":"provider restored"}
        self.assertEqual(stop_gate(q,[a])["next"]["id"],"b")
        self.assertTrue(stop_gate(q[:1],[a])["stop_allowed"])
    def test_stale_blocker(self):
        self.assertFalse(stop_gate([{"id":"a","stage":"OPEN","priority":1,"blocked":"old"}],[])["stop_allowed"])
    def test_empty(self):
        self.assertTrue(stop_gate([],[])["stop_allowed"])

    def test_documented_blocker_does_not_hold_executable_queue(self):
        blocked = {"id": "private", "stage": "OPEN", "priority": 1,
                   "blocked": "Private consumer boundary",
                   "evidence": {"BLOCKED": "docs/REPORT_CONTRACT.md"},
                   "checkpoint": {"updated_at": "2026-11-30", "last_action": "reviewed contract",
                                  "blocker": "Private consumer boundary", "next_step": "review in ChatGPT"}}
        waiting = stop_gate([blocked], [])
        self.assertTrue(waiting["stop_allowed"])
        self.assertEqual(waiting["status"], "WAIT")
        self.assertEqual(waiting["waiting"], ["private"])
        active = {"id": "public", "stage": "OPEN", "priority": 2}
        self.assertEqual(stop_gate([blocked, active], [])["next"]["id"], "public")

    def test_verified_item_requires_no_current_attempt(self):
        evidence = dict.fromkeys(("PR", "CI", "MERGED", "VERIFIED"), "recorded")
        item = {"id": "done", "stage": "VERIFIED", "priority": 1, "evidence": evidence}
        self.assertEqual(stop_gate([item], [])["status"], "COMPLETE")
