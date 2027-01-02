"""Regression coverage for previous-session research cards and timing evidence."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from factor_scoring import factor_cards, qualified_factor_stocks, snapshot_factor_session
from quote_quality import TW
from session_calendar import calendar
import factor_scoring
import research_ledger

DAY = "2026-12-21"
PREVIOUS = "2026-12-18"


def supplied_stock(code, target, status="PRIOR_SESSION", count=65):
    cal = calendar("XTAI")
    days = cal.sessions[cal.sessions.get_loc(target) - count + 1:cal.sessions.get_loc(target) + 1]
    columns = {"daily_ohlcv": [], "institutional": [], "margin": []}
    for i, day in enumerate(days):
        common = {"date": day.date().isoformat(), "stock_id": code}
        price = 100 + i
        columns["daily_ohlcv"].append({**common, "open": price, "close": price, "max": price+1,
                                       "min": price-1, "Trading_Volume": 1000})
        columns["institutional"].append({**common, "Foreign_Investor_buy":100,
            "Foreign_Investor_sell":0, "Foreign_Dealer_Self_buy":0, "Foreign_Dealer_Self_sell":0,
            "Investment_Trust_buy":20, "Investment_Trust_sell":0, "Dealer_buy":10, "Dealer_sell":0})
        columns["margin"].append({**common, "MarginPurchaseTodayBalance":1001+i,
                                   "MarginPurchaseYesterdayBalance":1000+i})
    return {section: {"status":status, "source_date":target, "history":rows, "data":rows[-1],
                      "data_kind":"daily","is_live":False} for section,rows in columns.items()}


def market(day=DAY, target=PREVIOUS, slot="morning", hour="08:20:00", status="PRIOR_SESSION", count=65):
    return {"trade_date_requested":day,"slot":slot,"fetched_at_taipei":f"{day}T{hour}+08:00",
            "collection_completed_at_taipei":f"{day}T{hour}+08:00",
            "stocks":{code:supplied_stock(code,target,status,count) for code in ("2330","0050")}}


class ResearchFactorSessionTests(unittest.TestCase):
    def test_real_calendar_monday_and_exceptional_holiday(self):
        self.assertEqual(snapshot_factor_session(market()),PREVIOUS)
        # 10/23 was the repository's audited typhoon closure, 10/26 observed holiday.
        self.assertEqual(snapshot_factor_session(market("2026-10-27","2026-10-22")), "2026-10-22")

    def test_evening_uses_completed_session_not_latest_returned_row(self):
        self.assertEqual(snapshot_factor_session(market(DAY,DAY,"evening","23:00:00","PASS")), DAY)
        self.assertEqual(snapshot_factor_session(market(DAY,PREVIOUS,"evening","06:00:00")), PREVIOUS)
        self.assertEqual(snapshot_factor_session(market(DAY,PREVIOUS,"evening","11:00:00")), PREVIOUS)
        snapshot = market()
        snapshot["fetched_at_taipei"] = "2026-12-21T08:20:00"
        self.assertIsNone(snapshot_factor_session(snapshot))

    def test_wrong_date_source_failure_and_future_rows_cannot_fill_gaps(self):
        snapshot = market()
        stocks = qualified_factor_stocks(snapshot,PREVIOUS)
        result = factor_cards(stocks,PREVIOUS)["2330"]
        self.assertEqual(result["source_date"], PREVIOUS)
        self.assertEqual(result["chip_flow"]["inst_net_5d_shares"], 650)
        future = deepcopy(snapshot["stocks"]["2330"]["daily_ohlcv"]["data"])
        future.update(date=DAY, close=99999)
        snapshot["stocks"]["2330"]["daily_ohlcv"]["history"].append(future)
        self.assertEqual(factor_cards(qualified_factor_stocks(snapshot,PREVIOUS),PREVIOUS)["2330"],result)
        snapshot["stocks"]["2330"]["institutional"]["status"] = "FAIL"
        self.assertIsNone(factor_cards(qualified_factor_stocks(snapshot,PREVIOUS),PREVIOUS)["2330"]
                          ["chip_flow"]["inst_net_5d_shares"])
        snapshot["stocks"]["2330"]["daily_ohlcv"]["source_date"] = DAY
        failed = factor_cards(qualified_factor_stocks(snapshot,PREVIOUS),PREVIOUS)["2330"]
        self.assertIsNone(failed["source_date"])
        self.assertEqual(failed["setup_regime"],"DATA_GAP")

    def test_duplicate_conflict_and_wrong_symbol_not_accepted(self):
        snapshot = market()
        stock = snapshot["stocks"]["2330"]
        conflict = {**stock["daily_ohlcv"]["data"],"close":1}
        stock["daily_ohlcv"]["history"].append(conflict)
        self.assertIsNone(factor_cards(qualified_factor_stocks(snapshot,PREVIOUS),PREVIOUS)["2330"]["source_date"])
        snapshot = market()
        snapshot["stocks"]["2330"]["margin"]["data"]["stock_id"] = "0050"
        self.assertIsNone(factor_cards(qualified_factor_stocks(snapshot,PREVIOUS),PREVIOUS)["2330"]["chip_flow"]["margin_change_5d"])

    def test_missing_session_not_silently_counted_in_factor_window(self):
        snapshot = market()
        snapshot["stocks"]["2330"]["daily_ohlcv"]["history"].pop(-3)
        card = factor_cards(qualified_factor_stocks(snapshot,PREVIOUS),PREVIOUS)["2330"]
        self.assertEqual(card["bars_available"],2)
        self.assertIsNone(card["trend"]["close_vs_sma20_pct"])
        self.assertIsNone(card["chip_flow"]["inst_net_5d_shares"])

    def test_canonical_target_keeps_provider_prior_session_status(self):
        snapshot = market()
        snapshot["target_session_date"] = PREVIOUS
        for stock in snapshot["stocks"].values():
            for item in stock.values():
                item.update(status="PASS",provider_status="PRIOR_SESSION",target_session=PREVIOUS)
        self.assertEqual(snapshot_factor_session(snapshot), PREVIOUS)
        self.assertEqual(factor_cards(qualified_factor_stocks(snapshot,PREVIOUS),PREVIOUS)["2330"]["source_date"],PREVIOUS)

    def run_ledger(self, snapshot, now):
        with TemporaryDirectory() as tmp:
            prior = Path.cwd()
            try:
                os.chdir(tmp)
                src = Path("out") / snapshot["trade_date_requested"] / (snapshot["slot"] + ".json")
                src.parent.mkdir(parents=True)
                src.write_text(json.dumps(snapshot),encoding="utf-8")
                with patch.dict(os.environ,{"SOURCE_SNAPSHOT":str(src),"REPORT_SLOT":snapshot["slot"]}), \
                        patch.object(research_ledger,"datetime", wraps=datetime) as clock, redirect_stdout(io.StringIO()):
                    clock.now.return_value=now
                    research_ledger.main()
                dst = src.parent / ("research-" + snapshot["slot"] + ".json")
                result=json.loads(dst.read_text())
                self.assertEqual(result["source_snapshot_sha256"],hashlib.sha256(src.read_bytes()).hexdigest())
                return result
            finally:
                os.chdir(prior)

    def test_research_ledger_early_short_history_and_late_full_history(self):
        early=self.run_ledger(market(count=40),datetime(2026,12,21,8,30,tzinfo=TW))
        late=self.run_ledger(market(hour="14:52:00"),datetime(2026,12,21,14,53,tzinfo=TW))
        self.assertEqual(early["factor_as_of"],PREVIOUS)
        self.assertEqual(early["research_timing"],"PREOPEN_GENERATED")
        self.assertEqual(early["coverage"]["factor_cards_available"],2)
        self.assertEqual(early["coverage"]["institutional_current_day"],0)
        self.assertEqual(early["coverage"]["margin_current_day"],0)
        for section in ("daily_ohlcv", "institutional", "margin"):
            self.assertEqual(early["coverage"][section + "_factor_as_of"],2)
        self.assertEqual(early["coverage"]["factor_cards_sma60_available"],0)
        self.assertEqual(early["factor_cards"]["2330"]["chip_flow"]["inst_net_5d_shares"],650)
        self.assertEqual(early["hypotheses"],[])
        self.assertEqual(late["factor_as_of"],PREVIOUS)
        self.assertEqual(late["research_timing"],"POST_OPEN_OR_REPLAY")
        self.assertEqual(late["coverage"]["factor_cards_sma60_available"],2)
        self.assertFalse(early["formal_sample_eligible"])
        self.assertFalse(late["formal_sample_eligible"])
        self.assertEqual(late["publication_evidence"],"NOT_CHECKED")

    def test_report_collector_to_canonical_sma60(self):
        import collect_market
        from report_scenarios import build_report, render_markdown

        # Reproduce 60 calendar days being insufficient; provider returns historical
        # rows from one query per dataset, no dependence on a local accumulation.
        calls = []
        datasets = {"TaiwanStockPrice": "daily_ohlcv",
                    "TaiwanStockInstitutionalInvestorsBuySellWide": "institutional",
                    "TaiwanStockMarginPurchaseShortSale": "margin"}

        def finmind(dataset, code, start, end):
            calls.append((dataset, code, start, end))
            # Return the latest 80 actual completed sessions, filtered to query dates.
            return [r for r in supplied_stock(code, PREVIOUS, count=80)[datasets[dataset]]["history"]
                    if start <= r["date"] <= end]

        with TemporaryDirectory() as tmp:
            previous = Path.cwd()
            try:
                os.chdir(tmp)
                with patch.dict(os.environ, {"REPORT_SLOT": "morning", "COLLECTION_PROFILE": "report"}), \
                     patch.object(collect_market, "STOCKS", {"2330": "TWSE", "0050": "TWSE"}), \
                     patch.object(collect_market, "finmind", side_effect=finmind), \
                     patch.object(collect_market, "mcp", side_effect=OSError("offline fixture")), \
                     patch.object(collect_market.time, "sleep"), \
                     patch.object(collect_market, "datetime", wraps=datetime) as clock, \
                     redirect_stdout(io.StringIO()):
                    clock.now.return_value = datetime(2026, 12, 21, 8, 23, tzinfo=TW)
                    collect_market.main()
                raw = json.loads(Path(f"out/{DAY}/morning.json").read_text())
            finally:
                os.chdir(previous)
        self.assertEqual(len(calls), 6)
        for dataset, code, start, end in calls:
            days = 120 if dataset == "TaiwanStockPrice" else 60
            self.assertEqual(start, (datetime.fromisoformat(DAY).date() - timedelta(days=days)).isoformat())
            self.assertEqual(end, DAY)
        self.assertGreater(raw["stocks"]["2330"]["daily_ohlcv"]["row_count"], 60)
        self.assertLess(raw["stocks"]["2330"]["institutional"]["row_count"], 60)
        at = datetime(2026, 12, 21, 8, 30, tzinfo=TW)
        report = build_report("morning", raw, checked_at=at)
        self.assertEqual(report["factor_coverage"]["sma60_available"], 2)
        card = report["factor_cards"]["2330"]
        self.assertEqual(card["source_date"], PREVIOUS)
        self.assertEqual(card["trend"]["sma60_twd"], 149.5)
        self.assertIn("SMA60 TWD", render_markdown(report))
        self.assertFalse(report["point_in_time_verified"])
        self.assertNotIn("history", report["stocks"]["2330"]["daily_ohlcv"])
        # Future observations and incomplete windows never manufacture an average.
        future = {**raw["stocks"]["2330"]["daily_ohlcv"]["data"], "date": DAY, "close": 99999}
        raw["stocks"]["2330"]["daily_ohlcv"]["history"].append(future)
        unchanged = build_report("morning", raw, checked_at=at)
        self.assertEqual(unchanged["factor_cards"]["2330"], card)
        raw["stocks"]["2330"]["daily_ohlcv"]["history"].pop(-4)
        gap = build_report("morning", raw, checked_at=at)
        self.assertIsNone(gap["factor_cards"]["2330"]["trend"]["sma60_twd"])
        self.assertEqual(gap["factor_coverage"]["sma60_available"], 1)
        raw["collection_completed_at_taipei"] = f"{DAY}T08:31:00+08:00"
        unavailable = build_report("morning", raw, checked_at=at)
        self.assertFalse(unavailable["factor_coverage"]["source_session_matches"])
        self.assertEqual(unavailable["factor_coverage"]["sma60_available"], 0)

    def test_factor_cli_uses_same_default_date(self):
        with TemporaryDirectory() as tmp:
            source=Path(tmp)/"input.json"
            source.write_text(json.dumps(market()),encoding="utf-8")
            out=io.StringIO()
            with patch("sys.argv",["factor_scoring.py",str(source)]),redirect_stdout(out):
                factor_scoring.main()
            self.assertEqual(json.loads(out.getvalue())["2330"]["source_date"],PREVIOUS)
