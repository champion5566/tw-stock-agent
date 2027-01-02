import json
import os
import unittest
from datetime import datetime, timedelta
from io import StringIO
from unittest.mock import patch

from external_radar import asset_url
from paper_actions import evaluate
from private_paper import (TW, VERSION, digest, freeze, settle, summarize_private,
                           verify, window, main, session_close)
from session_calendar import completed_session, calendar


class PrivatePaperTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2027, 1, 4, 8, 20, tzinfo=TW)
        self.target = completed_session("XTAI", self.now)["date"]
        self.entry, self.exit, self.cutoff = window(self.target)
        self.frozen = self.now + timedelta(minutes=1)
        self.after = session_close("XTAI", self.exit) + timedelta(minutes=1)

    def radar(self, target, closed, cutoff, now, clock):
        return {"status": "RESEARCH_ONLY", "retrospective": False,
                "target_session_date": target, "source_url": asset_url(target),
                "published_at": (closed + timedelta(minutes=1)).isoformat(),
                "fetched_at_taipei": now.isoformat(), "candidate_codes": ["9998", "9997"]}

    def daily(self, code, kind, minimum, target, clock):
        dates = [target]
        for _ in range(19):
            dates.append(calendar("XTAI").previous_session(dates[-1]).date().isoformat())
        rows = [{"date": d, "stock_id": code, "open": 98, "max": 101, "min": 97,
                 "close": 100, "Trading_Volume": 400000, "Trading_money": 40000000}
                for d in reversed(dates)]
        return {"history": rows}, {"source_url": "https://api.finmindtrade.com/api/v4/data",
                "dataset": "TaiwanStockPrice", "source_date": target, "status": "QUALIFIED",
                "qualified_rows": 20, "requested_at_taipei": self.now.isoformat(),
                "received_at_taipei": clock().isoformat()}

    def record(self):
        return freeze(self.now, lambda: self.frozen, self.daily, self.radar)

    def receipt(self, record):
        return {"sha256": digest(record), "created_at": self.frozen.isoformat()}

    def prices(self, dataset, code, start, end):
        return [{"date": day, "stock_id": code, "open": x, "max": x+1,
                 "min": x-1, "Trading_Volume": 1000} for day, x in
                ((start, 99 if code == "9998" else 100), (end, 105 if code == "9998" else 103))]

    def test_frozen_external_action_denied_by_default(self):
        d = self.record()
        self.assertEqual(d["status"], "FROZEN")
        self.assertEqual(d["action"]["symbol"], "9998")
        self.assertEqual(d["candidate_order"], ["9998", "9997"])
        self.assertEqual(d["action"]["limit"], 100)
        self.assertFalse(d["formal_sample_eligible"])
        self.assertEqual(evaluate(d["action"], self.frozen, lambda *a: None, self.exit)["status"], "INVALID_RULE")
        verify(d, self.receipt(d), self.after)

    def test_late_no_fallback_and_stale(self):
        self.assertEqual(freeze(self.cutoff, lambda: self.cutoff, self.daily, self.radar)["status"], "AFTER_CUTOFF")
        self.assertEqual(freeze(self.now, lambda: self.cutoff, self.daily, self.radar)["status"], "AFTER_CUTOFF")
        calls = []
        def gap(code, *args):
            calls.append(code)
            return {}, {"status": "MISSING"}
        d = freeze(self.now, lambda: self.frozen, gap, self.radar)
        self.assertEqual(d["status"], "INDEPENDENT_DATA_GAP")
        self.assertEqual(calls, ["9998"])
        self.assertIsNone(d["action"])
        def wrong_day(*a):
            item, proof = self.daily(*a)
            proof["source_date"] = "2026-12-01"
            return item, proof
        self.assertEqual(freeze(self.now, lambda: self.frozen, wrong_day, self.radar)["status"], "INDEPENDENT_DATA_GAP")

    def test_receipt_and_action_mutation(self):
        d = self.record()
        for receipt in ({"sha256": "wrong", "created_at": self.frozen.isoformat()},
                        {"sha256": digest(d), "created_at": self.cutoff.isoformat()}):
            with self.assertRaises(ValueError):
                verify(d, receipt, self.after)
        d["action"]["limit"] = 101
        with self.assertRaises(ValueError):
            verify(d, self.receipt(d), self.after)

    def test_pending_and_net_benchmark(self):
        d = self.record()
        def forbidden(*args):
            self.fail("future window fetched")
        self.assertEqual(settle(d, self.receipt(d), self.now + timedelta(minutes=2), forbidden)["status"], "PENDING_WINDOW")
        r = settle(d, self.receipt(d), self.after, self.prices)
        self.assertEqual(r["status"], "SIMULATED")
        self.assertAlmostEqual(r["net_return"], 105*.999*(1-.001425-.003)/(99*1.001*(1+.001425))-1)
        self.assertAlmostEqual(r["benchmark_net_return"], 103*.999*(1-.001425-.001)/(100*1.001*(1+.001425))-1)
        self.assertEqual(r["cash_return"], 0)

    def test_no_trigger_cash_and_one_price_missing(self):
        d = self.record()
        def above(*args):
            rows = self.prices(*args)
            if args[1] == "9998":
                rows[0].update(open=101,max=102,min=99)
            return rows
        r = settle(d, self.receipt(d), self.after, above)
        self.assertEqual(r["status"], "NOT_TRIGGERED_CASH")
        self.assertEqual(r["net_return"], 0)
        self.assertIsNotNone(r["benchmark_net_return"])
        def locked(*args):
            rows = self.prices(*args)
            if args[1] == "9998":
                rows[0].update(max=99,min=99)
            return rows
        r = settle(d, self.receipt(d), self.after, locked)
        self.assertEqual(r["status"], "NO_EXECUTION_EVIDENCE")
        self.assertIsNone(r["net_return"])

    def test_empty_vs_missing(self):
        def empty(*a):
            return {**self.radar(*a), "candidate_codes": []}
        d = freeze(self.now, lambda: self.frozen, self.daily, empty)
        self.assertEqual(settle(d, self.receipt(d), self.after, self.prices)["status"], "NO_ELIGIBLE_CASH")
        def missing(*a):
            return {**self.radar(*a), "status": "MISSING"}
        d = freeze(self.now, lambda: self.frozen, self.daily, missing)
        self.assertIsNone(settle(d, self.receipt(d), self.after, self.prices)["net_return"])

    def test_overlap_not_selected_by_outcome(self):
        first = {"version":VERSION, "formal_sample_eligible":False, "freeze_sha256":"a"*64, "entry_day": "2027-01-04", "exit_day": "2027-01-07", "status": "INDEPENDENT_DATA_GAP",
                 "net_return": None, "benchmark_net_return": None}
        second = {"version":VERSION, "formal_sample_eligible":False, "freeze_sha256":"b"*64, "entry_day": "2027-01-05", "exit_day": "2027-01-08", "status": "SIMULATED",
                  "net_return": 0.2, "benchmark_net_return": .05}
        third = {**second, "entry_day": "2027-01-08", "exit_day": "2027-01-13", "status": "NOT_TRIGGERED_CASH",
                 "net_return": 0}
        s = summarize_private([second, third, first])
        self.assertEqual(s["overlapping_excluded"], ["2027-01-05"])
        self.assertEqual(s["distinct_settled_windows"], 1)
        self.assertEqual(s["simulated_executions"], 0)
        self.assertEqual(s["cash_windows"], 1)
        with self.assertRaises(ValueError):
            summarize_private([first, first])

    def test_sequential_overlap_before_fetch(self):
        # Separate calls - even missing Jan 4 permanently reserves its cohort.
        d = self.record()
        self.assertEqual(d["entry_day"], "2027-01-04")
        self.assertEqual(d["exit_day"], "2027-01-07")
        def forbidden(*a): self.fail("overlap fetched")
        later = self.now + timedelta(days=1)
        self.assertEqual(freeze(later, lambda: later, forbidden, forbidden)["status"], "OVERLAPPING_EXCLUDED")
        next_day = self.now + timedelta(days=4)
        self.assertEqual(freeze(next_day, lambda: next_day, self.daily, self.radar)["entry_day"], "2027-01-08")
        bogus = {"version":VERSION, "formal_sample_eligible":False, "freeze_sha256":"a"*64, "entry_day": "2027-01-04", "exit_day": "2027-01-07", "status": "INDEPENDENT_DATA_GAP",
                 "net_return": 0.5, "benchmark_net_return": 0.1}
        with self.assertRaises(ValueError): summarize_private([bogus])
        bogus.update(status="SIMULATED", net_return=float("nan"))
        with self.assertRaises(ValueError): summarize_private([bogus])

    def test_pinned_benchmark_no_refetch(self):
        d = self.record()
        proofs = {}
        for day, x in ((self.entry,100), (self.exit,103)):
            proofs[day] = {"revision": "a"*40, "path": f"reports/{day}/evening.json",
                           "section": {"status":"PASS", "source_date":day, "data": {"date":day,
                               "stock_id":"0050", "open":x, "max":x+1, "min":x-1, "Trading_Volume":1000}}}
        def only_stock(dataset, code, start, end):
            self.assertEqual(code, "9998")
            return self.prices(dataset, code, start, end)
        result = settle(d, self.receipt(d), self.after, only_stock, proofs)
        self.assertEqual(result["status"], "SIMULATED")
        self.assertTrue(result["benchmark_refs"][0].startswith("a"*40))

    def test_cli_ci_denies_and_private_stdout(self):
        with patch.dict(os.environ, {"CI": "true"}), patch("sys.stdout", new_callable=StringIO) as out:
            with self.assertRaises(SystemExit):
                main()
            self.assertEqual(out.getvalue(), "")
        record = self.record()
        with patch.dict(os.environ, {}, clear=True), patch("sys.argv", ["private_paper", "--freeze"]), \
             patch("private_paper.freeze", return_value=record), patch("sys.stdout", new_callable=StringIO) as out:
            main()
            result = json.loads(out.getvalue())
        self.assertEqual(result["sha256"], digest(record))
        self.assertEqual(result["record"]["action"]["symbol"], "9998")
