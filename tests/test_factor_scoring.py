from copy import deepcopy
from datetime import date, timedelta
import unittest

from factor_scoring import factor_cards
from instruments import REPORT_STOCKS, WATCH_STOCKS


DAYS = [(date(2026, 8, 1) + timedelta(days=i)).isoformat() for i in range(65)]
DAY = DAYS[-1]


def stock(step, inflow=100):
    bars = []
    flows = []
    margin = []
    for i, day in enumerate(DAYS):
        close = 100 + i * step
        bars.append({"date": day, "close": close, "max": close + 1,
                     "min": close - 1, "Trading_Volume": 1000})
        flows.append({"date": day, "Foreign_Investor_buy": max(inflow, 0),
                      "Foreign_Investor_sell": max(-inflow, 0),
                      "Foreign_Dealer_Self_buy": 0, "Foreign_Dealer_Self_sell": 0,
                      "Investment_Trust_buy": 20, "Investment_Trust_sell": 0,
                      "Dealer_buy": 10, "Dealer_sell": 0})
        margin.append({"date": day, "MarginPurchaseTodayBalance": 1001 + i,
                       "MarginPurchaseYesterdayBalance": 1000 + i})
    return {section: {"history": rows} for section, rows in
            (("daily_ohlcv", bars), ("institutional", flows), ("margin", margin))}


class FactorScoringTests(unittest.TestCase):
    def test_bullish_accumulation_and_paired_stock_and_benchmark_returns(self):
        result = factor_cards({"2330": stock(1), "0050": stock(0.2)}, DAY)
        self.assertEqual(set(result), set(REPORT_STOCKS + WATCH_STOCKS))
        card = result["2330"]
        self.assertEqual(card["setup_regime"], "UPTREND_CHIP_ACCUMULATION")
        self.assertEqual(card["trend"]["ma_alignment"], "BULL")
        self.assertAlmostEqual(card["relative_strength"]["rs_vs_0050_20d_pct"],
                               (164 / 144 - 112.8 / 108.8) * 100)
        self.assertEqual(card["chip_flow"]["inst_net_5d_shares"], 650)
        self.assertEqual(card["chip_flow"]["foreign_net_5d_shares"], 500)
        self.assertEqual(card["chip_flow"]["trust_net_5d_shares"], 100)
        self.assertAlmostEqual(card["chip_flow"]["inst_net_5d_vol_ratio"], 0.13)

    def test_distribution_takes_priority_over_accumulation(self):
        equity = stock(1)
        equity["daily_ohlcv"]["history"][-1].update(max=175, min=163, Trading_Volume=2000)
        card = factor_cards({"2330": equity, "0050": stock(0.2)}, DAY)["2330"]
        self.assertEqual(card["setup_regime"], "DISTRIBUTION_RISK")
        self.assertEqual(card["volume_price"]["volume_ratio_20d"], 2)
        self.assertLess(card["volume_price"]["close_location_value"], 0.35)

    def test_atr_point_risk_percentage_cap_and_zero_range(self):
        equity = stock(1)
        for bar in equity["daily_ohlcv"]["history"]:
            bar.update(max=bar["close"] + 5, min=bar["close"] - 5)
        risk = factor_cards({"2330": equity}, DAY)["2330"]["volatility_risk"]
        self.assertEqual(risk["atr14"], 10)
        self.assertEqual(risk["stop_ref_2atr"], 144)
        self.assertAlmostEqual(risk["stop_distance_pct"], 20 / 164 * 100)
        self.assertAlmostEqual(risk["risk_1pct_max_weight_pct"], 8.2)
        self.assertIs(risk["research_reference_only"], True)
        equity = stock(1)
        equity["daily_ohlcv"]["history"][-1].update(max=164, min=164)
        card = factor_cards({"2330": equity}, DAY)["2330"]
        self.assertIsNone(card["volume_price"]["close_location_value"])
        self.assertEqual(card["volatility_risk"]["risk_1pct_max_weight_pct"], 25)
        flat = stock(0)
        for bar in flat["daily_ohlcv"]["history"]:
            bar.update(max=100, min=100)
        self.assertIsNone(factor_cards({"2330": flat}, DAY)["2330"]["volatility_risk"]["risk_1pct_max_weight_pct"])

    def test_missing_stale_and_unpaired_inputs_remain_null(self):
        equity = stock(1)
        equity["daily_ohlcv"]["history"].pop(-4)
        equity["institutional"]["history"].pop()
        equity["margin"]["history"].pop()
        cards = factor_cards({"2330": equity, "0050": stock(0)}, DAY)
        missing, incomplete = cards["3707"], cards["2330"]
        self.assertEqual(missing["trend"]["ma_alignment"], "INSUFFICIENT")
        self.assertIsNone(missing["volatility_risk"]["atr14"])
        self.assertIsNone(incomplete["relative_strength"]["rs_vs_0050_5d_pct"])
        self.assertIsNone(incomplete["chip_flow"]["inst_net_5d_shares"])
        self.assertIsNone(incomplete["chip_flow"]["margin_change_5d"])
        equity["daily_ohlcv"]["history"].pop()
        self.assertIsNone(factor_cards({"2330": equity}, DAY)["2330"]["trend"]["close_vs_sma20_pct"])

    def test_future_rows_cannot_change_point_in_time_result(self):
        equity, base = stock(1), stock(0.2)
        expected = factor_cards({"2330": equity, "0050": base}, DAY)
        future = (date.fromisoformat(DAY) + timedelta(days=1)).isoformat()
        for item in (equity, base):
            for section in item.values():
                row = deepcopy(section["history"][-1])
                row.update(date=future, close=9000, Trading_Volume=9000)
                section["history"].append(row)
        self.assertEqual(factor_cards({"2330": equity, "0050": base}, DAY), expected)
