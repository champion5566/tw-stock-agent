from datetime import date, datetime, timedelta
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
        self.assertEqual(us["VIX"]["price"], 20)
        self.assertIsNone(us["VIX"]["change_pct"])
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
        generation = next(s for s in steps if s.get("name") == "Generate briefing")
        self.assertIn("GITHUB_STEP_SUMMARY", generation["run"])
        intraday = yaml.safe_load(path.with_name("intraday-on-demand.yml").read_text())
        existing = next(s["env"] for s in intraday["jobs"]["quote"]["steps"] if s.get("env"))
        self.assertEqual({name: generation["env"][name] for name in existing}, existing)


    def test_yahoo_delayed_return_feeds_sandbox_preview_and_tx_snapshot_is_labeled(self):
        us = unknown_us(LIVE, True)
        bar = {"status": "PASS", "source_date": "2026-11-30", "price": 1000,
               "cash_session_closed_at": "2026-12-01T05:00:00+08:00"}
        yahoo = {"status": "PASS", "is_live": False, "price": 1010,
                 "latest_bar_at_taipei": "2026-12-02T00:30:00+08:00", "source": "Yahoo"}
        us["SOX"] = adhoc.us_quote(yahoo, bar, LIVE, True, "2026-11-30")
        self.assertAlmostEqual(us["SOX"]["change_pct"], 1)
        stale = adhoc.us_quote({**yahoo, "latest_bar_at_taipei": "2026-12-02T00:20:00+08:00"},
                               bar, LIVE, True, "2026-11-30")
        self.assertIsNone(stale["price"])
        market, start = adhoc.tx_clock(LIVE, lambda day: True)
        tx = adhoc.tx_quote(LIVE, market, start, {"status": "NOT_CONFIGURED"}, [
            {"price": 42044, "status": "PASS", "trade_time": "2026-12-01T22:52:12+08:00"}],
            [], "2026-12-01")
        report = adhoc.briefing(LIVE, us, "OPEN", tx, snapshot(), "fixture", [])
        self.assertEqual(report["opening_what_if"]["delayed_us_inputs"], ["SOX"])
        self.assertIsNone(tx["implied_return_pct"])
        md = adhoc.render(report)
        self.assertIn("台指期延遲快照 42,044.00", md)
        for name in ("V2-CROSS-BLEND", "V3-SHRINK-075", "Shadow-Adaptive-Preview"):
            self.assertIn(f"{name}（盤中延遲試算）", md)

    def test_factor_source_prefers_full_prior_session_same_date(self):
        target = "2026-12-01"
        day = date.fromisoformat(target)
        def raw(length, status, stamp):
            history = [{"date": (day - timedelta(days=length - 1 - i)).isoformat(),
                        "close": 100 + i, "max": 101 + i, "min": 99 + i,
                        "Trading_Volume": 1000} for i in range(length)]
            return {"fetched_at_taipei": stamp, "stocks": {
                code: {"daily_ohlcv": {"status": status, "source_date": target,
                                       "data": history[-1], "history": history}}
                for code in adhoc.CODES}}
        full = "2026-12-02/evening.json"
        blobs = {
            "reports/2026-12-01/evening.json": {"generated_at_taipei": "2026-12-01T22:50:00+08:00",
                "market_context": {"TAIEX": {"status": "PASS", "source_date": target, "close": 42000}}},
            "2026-12-01/observations/evening/short.json": raw(40, "PASS", "2026-12-01T22:52:00+08:00"),
            full: raw(61, "PRIOR_SESSION", "2026-12-02T00:28:00+08:00"),
        }
        result = adhoc.snapshot_inputs(set(blobs), blobs.__getitem__, LIVE, target)
        self.assertEqual(result["cards_path"], full)
        self.assertTrue(all(c["bars_available"] == 61 and c["trend"]["ma_alignment"] == "BULL"
                            for c in result["cards"].values()))


class CompletedBarReuseTests(unittest.TestCase):
    def test_exact_completed_bar_reused_only_for_matching_date_symbol_and_clock(self):
        row = {"ticker": "^SOX", "status": "PASS", "session_completed": True, "source_date": "2026-12-04",
               "price": 5000, "cash_session_closed_at": "2026-12-04T21:00:00Z", "source": "fixture",
               "change_status": "PASS", "change_pct": 1, "snapshot_path": "cross.json"}
        for change in ({}, {"ticker": "^VIX"}, {"cash_session_closed_at": "2026-12-04T20:00:00Z"},
                       {"session_completed": False}, {"source_date": "2026-12-03"}, {"price": 0}):
            with self.subTest(change=change), patch.object(adhoc, "US_NAMES", ("SOX",)), \
                    patch.object(adhoc, "regular_close", side_effect=OSError) as fetch:
                results, _ = adhoc.collect_us(WEEKEND, False, "2026-12-04", {},
                                               {("SOX", "2026-12-04"): {**row, **change}})
                self.assertEqual(fetch.call_count, int(bool(change)))
                self.assertEqual(results["SOX"]["price"], None if change else 5000)
                if not change:
                    self.assertIn("cross.json", results["SOX"]["source"])

    def test_watchlist_has_no_duplicate_queries(self):
        from collect_cross_market import ASSETS
        symbols = [ticker for group in ASSETS["us"].values() for ticker in group.values()]
        self.assertEqual(len(set(symbols)), len(symbols))
        self.assertEqual(set(adhoc.US_SYMBOLS), set(adhoc.US_NAMES))
