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


class ExplicitCandidatesTest(unittest.TestCase):
    NOW = datetime.fromisoformat("2026-12-31T23:00:00+08:00")
    TARGET = "2026-12-31"
    CODES = ("6667", "2467")

    def rows(self, dataset, code, start, end):
        cal = adhoc.calendar("XTAI")
        i = cal.sessions.get_loc(self.TARGET)
        dates = cal.sessions[i - 79:i + 1]
        for j, day in enumerate(dates):
            day = day.date().isoformat()
            price = 100 + j if code == "6667" else 200 - j if code == "2467" else 100 + j / 2
            row = {"stock_id": code, "date": day}
            if dataset == "TaiwanStockPrice":
                row.update(close=price, open=price, max=price + 1, min=price - 1,
                           Trading_Volume=1000, Trading_money=price*1000)
            elif dataset == "TaiwanStockInstitutionalInvestorsBuySellWide":
                row.update(Foreign_Investor_buy=10, Foreign_Investor_sell=0,
                           Foreign_Dealer_Self_buy=0, Foreign_Dealer_Self_sell=0,
                           Investment_Trust_buy=0, Investment_Trust_sell=0, Dealer_buy=0, Dealer_sell=0)
            else:
                row.update(MarginPurchaseTodayBalance=101, MarginPurchaseYesterdayBalance=100)
            if start <= day <= end:
                yield row

    def provider(self, *args):
        return list(self.rows(*args))

    def test_candidate_cli_only_queries_requested_stocks_and_comparator(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "out" / "adhoc"
            with patch("adhoc_briefing.datetime", wraps=datetime) as clock, \
                 patch("adhoc_briefing.snapshot_reader", return_value=(set(), None, "fixture")), \
                 patch("adhoc_briefing.finmind", side_effect=self.provider) as source, \
                 patch("adhoc_briefing.collect_us") as us, patch("adhoc_briefing.http_json") as tx, \
                 patch("adhoc_briefing.collect_quotes") as broker, patch("sys.argv", [
                     "adhoc_briefing.py", "--candidates", *self.CODES, "--out", str(out),
                     "--filing", "6667=https://mops.twse.com.tw/example"]):
                clock.now.return_value = self.NOW
                adhoc.main()
            self.assertEqual(source.call_count, 7)
            self.assertEqual({(c.args[0], c.args[1]) for c in source.call_args_list},
                             {(dataset, code) for dataset in adhoc.CANDIDATE_DATASETS.values() for code in self.CODES}
                             | {("TaiwanStockPrice", "0050")})
            self.assertTrue(all(c.args[-1] == self.TARGET for c in source.call_args_list))
            us.assert_not_called()
            tx.assert_not_called()
            broker.assert_not_called()
            data = json.loads((out / "candidates-latest.json").read_text())
            md = (out / "candidates-latest.md").read_text()
            self.assertFalse(data["formal_sample_eligible"])
            self.assertEqual(list(data["stocks"]), list(self.CODES))
            self.assertEqual(data["target_session_date"], self.TARGET)
            first = data["stocks"]["6667"]
            self.assertEqual(first["close"], 179)
            self.assertEqual(first["card"]["trend"]["sma20_twd"], 169.5)
            self.assertEqual(first["card"]["trend"]["sma60_twd"], 149.5)
            self.assertEqual(first["card"]["chip_flow"]["foreign_net_5d_shares"], 50)
            self.assertEqual(first["liquidity"]["average_volume_20d_shares"], 1000)
            self.assertIsNotNone(first["card"]["relative_strength"]["rs_vs_0050_20d_pct"])
            self.assertEqual(first["user_supplied_filing_references"][0]["status"], "USER_REFERENCE_NOT_VERIFIED")
            self.assertIn("SMA60", md)
            self.assertIn("外資5日淨股", md)
            self.assertFalse((out / "briefing-latest.json").exists())
            self.assertFalse((out.parent / "ledger").exists())

    def test_cache_reuses_only_valid_dated_sections_and_fetches_missing_ones(self):
        # All valid 0050 rows, plus one candidate's prices; one stale or
        # incomplete section cannot masquerade as complete.
        day = self.TARGET
        data = {"trade_date_requested": day, "slot": "evening",
                "fetched_at_taipei": day + "T22:00:00+08:00",
                "collection_completed_at_taipei": day + "T22:01:00+08:00", "stocks": {}}
        for code in ("6667", "0050"):
            dataset = "TaiwanStockPrice"
            rows = self.provider(dataset, code, "2026-09-01", day)
            data["stocks"][code] = {"daily_ohlcv": {"status": "PASS", "dataset": dataset,
                "data_kind": "daily", "is_live": False, "source_date": day, "data": rows[-1], "history": rows}}
        path = day + "/evening.json"
        with patch("adhoc_briefing.finmind", side_effect=self.provider) as source:
            report = adhoc.candidate_briefing(self.NOW, self.CODES, {path}, lambda p: data, "archive",
                                             clock=lambda: self.NOW)
        self.assertEqual(source.call_count, 5)
        self.assertEqual(report["stocks"]["6667"]["source_evidence"]["daily_ohlcv"]["snapshot_path"], path)
        self.assertEqual(report["benchmark"]["source_evidence"]["snapshot_path"], path)
        # Exact source but future receipt cannot be reused.
        data["collection_completed_at_taipei"] = "2027-01-01T00:00:00+08:00"
        with patch("adhoc_briefing.finmind", side_effect=self.provider) as source:
            adhoc.candidate_briefing(self.NOW, self.CODES, {path}, lambda p: data, "archive", clock=lambda: self.NOW)
        self.assertEqual(source.call_count, 7)

    def test_gap_conflict_future_and_missing_flow_remain_explicit(self):
        def provider(dataset, code, start, end):
            rows = self.provider(dataset, code, start, end)
            if code == "6667" and dataset == "TaiwanStockPrice":
                rows.pop(-5)
                rows.append({**rows[-1], "date": "2027-01-04", "close": 999999})
            if code == "2467" and dataset == "TaiwanStockPrice":
                rows.append({**rows[-1], "close": 999})
            if dataset == "TaiwanStockInstitutionalInvestorsBuySellWide":
                return []
            return rows
        with patch("adhoc_briefing.finmind", side_effect=provider):
            report = adhoc.candidate_briefing(self.NOW, self.CODES, clock=lambda: self.NOW)
        a, b = (report["stocks"][code] for code in self.CODES)
        self.assertEqual(a["close"], 179)
        self.assertIsNone(a["card"]["trend"]["sma60_twd"])
        self.assertEqual(a["source_evidence"]["daily_ohlcv"]["discarded_rows"], 1)
        self.assertIsNone(a["card"]["chip_flow"]["foreign_net_5d_shares"])
        self.assertIsNone(b["close"])
        self.assertEqual(b["source_evidence"]["daily_ohlcv"]["status"], "INCOMPLETE_OR_CONFLICTING_HISTORY")
        self.assertIsNone(b["card"]["trend"]["sma60_twd"])

    def test_invalid_or_duplicate_candidate_rejected_before_network(self):
        for values in ([], ["6667", "6667"], ["6667", "2467", "0050", "2330"], ["--bad"]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                adhoc.candidate_symbols(values)
        with self.assertRaises(ValueError):
            adhoc.candidate_filings(["2330=https://mops.twse.com.tw/example"], self.CODES)
