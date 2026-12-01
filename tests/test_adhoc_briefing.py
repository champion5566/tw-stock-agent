from datetime import datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import yaml

import adhoc_briefing as adhoc
from scripts.publish_overlay import overlay


LIVE = datetime.fromisoformat("2026-12-02T00:45:00+08:00")
WEEKEND = datetime.fromisoformat("2026-12-06T16:00:00+08:00")


def snapshot():
    return {"taiwan": {"date": "2026-12-01", "close": 42000, "freshness": "CLOSED_BAR",
                       "source_path": "reports/2026-12-01/evening.json"},
            "cards": {}, "closes": {}, "cards_path": None, "research_path": None, "research": {},
            "scoreboard": {}, "us_snapshot": {}, "tx_quotes": [], "tx_rows": []}


def unknown_us(now, active=False):
    return {name: adhoc.us_quote({}, {}, now, active, "2026-11-30") for name in adhoc.US_NAMES}


class AdhocBriefingTest(unittest.TestCase):
    def test_late_night_live_uses_same_contract_and_existing_baseline(self):
        us = unknown_us(LIVE, True)
        us["SOX"] = adhoc.us_quote(
            {"status": "PASS", "is_live": True, "price": 990,
             "trade_time_utc": "2026-12-01T16:44:00Z", "source": "mock live"},
            {"status": "PASS", "source_date": "2026-11-30", "price": 1000,
             "cash_session_closed_at": "2026-12-01T05:00:00+08:00"}, LIVE, True, "2026-11-30",
        )
        market, start = adhoc.tx_clock(LIVE, lambda day: day == "2026-12-01")
        official = [{"Date": "20261201", "Contract": "TX", "TradingSession": "一般",
                     "ContractMonth(Week)": "202612", "SettlementPrice": "42000"},
                    {"Date": "20261201", "Contract": "TX", "TradingSession": "一般",
                     "ContractMonth(Week)": "202701", "SettlementPrice": "25000"}]
        tx = adhoc.tx_quote(LIVE, market, start, {"price": 42420, "status": "PASS",
                           "trade_time": LIVE.isoformat(), "delivery_month": "202612", "source": "Shioaji"},
                           [], official, "2026-12-01")
        report = adhoc.briefing(LIVE, us, "OPEN", tx, snapshot(), "fixture", [])
        self.assertAlmostEqual(report["tx"]["implied_return_pct"], 1)
        self.assertEqual(report["opening_what_if"]["models"]["V1-TX-ZERO-BASIS"]["center"], 42420)
        v2 = report["opening_what_if"]["models"]["V2-CROSS-BLEND"]["delta"]
        self.assertAlmostEqual(report["shadow_adaptive_preview"]["delta"], v2 * 0.75)
        md = adhoc.render(report)
        self.assertIn("SOX 與台指期", md)
        self.assertIn(adhoc.WATERMARK, md)
        self.assertFalse(report["formal_sample_eligible"])

    def test_weekend_labels_closed_and_uses_dated_completed_us_bar(self):
        market, start = adhoc.tx_clock(WEEKEND, lambda day: False)
        old = {"price": 42000, "status": "PASS", "trade_time": "2026-12-04T20:00:00+08:00"}
        tx = adhoc.tx_quote(WEEKEND, market, start, {}, [old], [], "2026-12-04")
        self.assertEqual(tx["freshness"], "CLOSED")
        self.assertIsNone(tx["price"])
        self.assertEqual(tx["last_observation"]["price"], 42000)
        us = unknown_us(WEEKEND)
        us["SP500"] = adhoc.us_quote({}, {"status": "PASS", "source_date": "2026-12-04",
            "cash_session_closed_at": "2026-12-05T05:00:00+08:00", "price": 7000,
            "change_status": "PASS", "change_pct": -0.5}, WEEKEND, False, "2026-12-04")
        md = adhoc.render(adhoc.briefing(WEEKEND, us, "CLOSED", tx, snapshot(), "fixture", []))
        self.assertIn("| SP500 | 7,000.00 | -0.50% | CLOSED_BAR", md)
        self.assertIn("| V1-TX-ZERO-BASIS | N/A | N/A |", md)

    def test_missing_tx_partial_yahoo_and_publisher_exclusion(self):
        us = unknown_us(LIVE, True)
        us["VIX"] = adhoc.us_quote(
            {"status": "PASS", "price": 20, "latest_bar_at_taipei": LIVE.isoformat(),
             "is_live": False, "source": "Yahoo"}, {}, LIVE, True, "2026-11-30",
        )
        tx = adhoc.tx_quote(LIVE, "NIGHT_SESSION", LIVE, {}, [], [], "2026-12-01")
        self.assertIsNone(tx["price"])
        self.assertIsNone(tx["implied_return_pct"])
        self.assertIsNone(us["VIX"]["price"])
        self.assertEqual(us["VIX"]["freshness"], "DELAYED")
        report = adhoc.briefing(LIVE, us, "OPEN", tx, snapshot(), "fixture", [])
        self.assertIsNone(report["shadow_adaptive_preview"])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "ledger/model_scoreboard.json"
            ledger.parent.mkdir()
            ledger.write_bytes(b'{"formal":{"rows":[]}}')
            original = ledger.read_bytes()
            out = root / "out" / "adhoc"
            with patch("adhoc_briefing.snapshot_reader", return_value=(
                {"ledger/model_scoreboard.json"}, lambda path: json.loads(ledger.read_bytes()), "fixture"
            )), patch("adhoc_briefing.collect_us", return_value=(us, None)), patch(
                "adhoc_briefing.http_json", return_value=[]
            ), patch("adhoc_briefing.collect_quotes", return_value={}), patch(
                "sys.argv", ["adhoc_briefing.py", "--out", str(out)]
            ):
                adhoc.main()
            self.assertEqual(ledger.read_bytes(), original)
            self.assertTrue((out / "briefing-latest.json").is_file())
            self.assertTrue((out / "briefing-latest.md").is_file())
            overlay(root / "out", root / "published", LIVE)
            self.assertFalse((root / "published" / "adhoc").exists())

    def test_manual_workflow_only_uses_read_permissions(self):
        path = Path(__file__).resolve().parents[1] / ".github/workflows/adhoc-briefing.yml"
        workflow = yaml.safe_load(path.read_text())
        self.assertEqual(set(workflow.get("on", workflow.get(True))), {"workflow_dispatch"})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        steps = workflow["jobs"]["briefing"]["steps"]
        self.assertTrue(all(not s["with"]["persist-credentials"] for s in steps if s.get("uses", "").startswith("actions/checkout")))
        self.assertIn("GITHUB_STEP_SUMMARY", next(s["run"] for s in steps if s.get("name") == "Generate briefing"))
