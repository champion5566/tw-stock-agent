from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

from flow_in_base_a import assess_day, outcome, summarize


class BaseATests(TestCase):
    def test_invalid_and_one_price_are_separate_from_valid_outcomes(self):
        row = {"open": 100, "max": 101.5, "min": 99, "close": 101}
        status, result = outcome(row, {"close": 100})
        self.assertEqual(status, "VALID")
        self.assertEqual(result["open_to_close_net"], Decimal(".00479"))
        self.assertEqual(summarize([result])["mfe_ge_1_5pct_rate"], 100)
        self.assertEqual(outcome(row, {})[0], "INVALID_OHLC_OR_PREVIOUS_CLOSE")
        self.assertEqual(outcome({**row, "max": 99}, {"close": 100})[0], "INVALID_OHLC_OR_PREVIOUS_CLOSE")
        self.assertEqual(outcome(dict.fromkeys(row, 100), {"close": 100})[0], "ONE_PRICE_SESSION")

    def test_late_archive_does_not_use_signals(self):
        morning = {"collection_completed_at_taipei": "2026-12-11T08:30:00+08:00"}
        groups, counts = assess_day("2026-12-11", morning, "2026-12-11T09:00:00+08:00", {}, {})
        self.assertEqual(groups, [])
        self.assertEqual(counts, {"SIGNAL_NOT_VERIFIED_BEFORE_OPEN": 1})

    def test_matched_controls_stay_in_same_date_industry_and_gap_cohort(self):
        symbols = ("2330", "2303", "2454", "2379")
        row = {"open": 100, "max": 102, "min": 99, "close": 101}
        morning = {"collection_completed_at_taipei": "2026-12-11T08:21:00+08:00", "stocks": {}}
        evening = {"stocks": {}}
        identity = {}
        for symbol in symbols:
            morning["stocks"][symbol] = {"daily_ohlcv": {"history": [
                {"stock_id": symbol, "date": "2026-12-10", "close": 100}]}}
            evening["stocks"][symbol] = {"daily_ohlcv": {"data": {
                **row, "date": "2026-12-11", "stock_id": symbol}}}
            identity[symbol] = {"industry": "半導體", "observed_at": "2026-12-11T08:00:00+08:00",
                                "source": "fixture"}
        identity["2379"]["industry"] = "other"
        passing = {"checks": {"liquidity": True, "amplitude": True, "flow_in": True}}
        control = {"checks": {**passing["checks"], "flow_in": False}}
        with patch("flow_in_base_a.screen_stock", side_effect=[passing, passing, control, control]):
            groups, counts = assess_day("2026-12-11", morning, "2026-12-11T08:22:00+08:00", evening, identity)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["signal_session"], "2026-12-10")
        self.assertEqual(groups[0]["cohort"], "restriction_data_gap")
        self.assertEqual((groups[0]["candidates"]["n"], groups[0]["controls"]["n"]), (2, 1))
        self.assertEqual(counts["RESTRICTION_DATA_GAP"], 4)

    def test_exclusions_distinguish_missing_result_and_invalid_values(self):
        from flow_in_base_a import dated_outcome
        row = {"stock_id": "2330", "date": "2026-12-11", "open": 100, "max": 102, "min": 99, "close": 101}
        target = ("2026-12-11", "2330")
        self.assertEqual(dated_outcome({**row, "date": "2026-12-10"}, {}, *target)[0], "MISSING_T_CLOSE")
        self.assertEqual(dated_outcome({**row, "min": 102}, {"close": 100}, *target)[0], "INVALID_T_OHLC")
        self.assertEqual(dated_outcome(row, {}, *target)[0], "OTHER_OUTCOME_GAP")


class ArchiveJoinTests(TestCase):
    day = "2026-12-11"
    stamp = "2026-12-11T22:52:00+08:00"
    row = {"date": day, "stock_id": "2330", "open": 100, "max": 102, "min": 99, "close": 101}

    def bundle(self, kind, **changes):
        monday = kind == "next"
        day = "2026-12-14" if monday else self.day
        fetched = day + ("T08:20:00+08:00" if monday else "T22:50:00+08:00")
        daily = {"data_kind": "daily", "is_live": False, "source_date": self.day,
                 "target_session": self.day, "provider_status": "PASS",
                 "status": "PRIOR_SESSION" if monday else "PASS", "data": self.row, **changes}
        return {"stocks": {"2330": {"daily_ohlcv": daily, "institutional": {"history": ["future"]}}},
                "trade_date_requested": day, "slot": "morning" if monday else "evening",
                "fetched_at_taipei": fetched, "source_fetched_at": {"market": fetched},
                "target_session_date": self.day, "execution_kind": "REPORT", "scenario": "evening"}

    def join(self, raw=None, report=None, following=None):
        from flow_in_base_a import resolve_outcomes
        sources = {f"{self.day}/evening.json": (raw or {}, self.stamp),
                   f"reports/{self.day}/evening.json": (report or {}, self.stamp),
                   "2026-12-14/morning.json": (following or {}, "2026-12-14T08:28:00+08:00")}
        with patch("flow_in_base_a.archive", side_effect=lambda rev, path: sources[path]):
            return resolve_outcomes("pinned", self.day, ["2330"])

    def test_report_recovers_prior_session_raw_and_preserves_provenance(self):
        raw = self.bundle("raw", status="PRIOR_SESSION", source_date="2026-12-10")
        result = self.join(raw, self.bundle("report"))
        self.assertEqual(result["stocks"]["2330"], {"daily_ohlcv": {"data": self.row}})
        self.assertEqual(result["evidence"]["2330"]["path"], "reports/2026-12-11/evening.json")
        self.assertEqual(result["evidence"]["2330"]["published_at"], self.stamp)

    def test_preview_wrong_session_bad_clock_and_failed_provider_rejected(self):
        report = self.bundle("report")
        for change in ({"execution_kind": "CURRENT_TIME_PREVIEW"}, {"target_session_date": "2026-12-10"},
                       {"source_fetched_at": {"market": "2026-12-11T13:04:00+08:00"}},
                       {"source_fetched_at": {"market": "2026-12-11T22:53:00+08:00"}},
                       {"source_fetched_at": {"market": "2026-12-11T22:51:00"}}):
            with self.subTest(change=change):
                self.assertFalse(self.join(report={**report, **change})["stocks"])
        for change in ({"provider_status": "FAIL"}, {"data": {**self.row, "stock_id": "2313"}},
                       {"data": {**self.row, "date": "2026-12-10"}}, {"is_live": True}):
            self.assertFalse(self.join(report=self.bundle("report", **change))["stocks"])

    def test_next_trading_day_supplies_only_whole_bar_and_never_signal(self):
        result = self.join(following=self.bundle("next"))
        self.assertEqual(result["stocks"]["2330"], {"daily_ohlcv": {"data": self.row}})
        self.assertEqual(result["evidence"]["2330"]["source"], "NEXT_SESSION")
        signals = {}
        _, counts = assess_day(self.day, {"stocks": {"2330": {}}}, self.stamp, result, {}, signal_audit=signals)
        self.assertFalse(signals)
        self.assertNotIn("VALID", counts)

    def test_stale_archived_reference_is_never_scored(self):
        result = self.join(following=self.bundle("next", status="STALE"))
        self.assertFalse(result["stocks"])
        self.assertEqual(result["evidence"]["2330"]["reference"]["status"], "REFERENCE_ONLY")

    def test_conflicting_bars_quarantined_and_duplicates_count_once(self):
        raw = self.bundle("raw")
        result = self.join(raw, self.bundle("report", data={**self.row, "close": 102}))
        self.assertFalse(result["stocks"])
        self.assertEqual(result["evidence"]["2330"]["status"], "CONFLICTING_T_OHLC")
        self.assertEqual(self.join(raw, self.bundle("report"))["evidence"]["2330"]["source"], "RAW")

    def test_invalid_and_one_price_remain_distinct(self):
        for price, expected in ((0, "INVALID_T_OHLC"), (100, "ONE_PRICE_SESSION")):
            row = {**self.row, **dict.fromkeys(("open", "max", "min", "close"), price)}
            result = self.join(report=self.bundle("report", data=row))
            self.assertEqual(result["evidence"]["2330"]["status"], expected)

    def test_misdated_signal_bundle_is_ineligible(self):
        morning = self.bundle("next")
        morning["collection_completed_at_taipei"] = "2026-12-11T08:20:00+08:00"
        _, counts = assess_day(self.day, morning, "2026-12-11T08:28:00+08:00", {}, {})
        self.assertEqual(counts["SIGNAL_NOT_VERIFIED_BEFORE_OPEN"], 1)
