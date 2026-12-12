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
