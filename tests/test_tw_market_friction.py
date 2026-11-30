import unittest

import pandas as pd
from backtesting import Strategy

from backtest_baseline import make_backtest
from tw_market_friction import cost_assumptions, is_limit_locked


class BuyOnce(Strategy):
    def init(self):
        pass

    def next(self):
        if len(self.data) == 2:
            self.buy(size=1)
        if len(self.data) == 3 and self.position:
            self.position.close()


def frame(locked=False):
    return pd.DataFrame({
        "Open": [100, 100, 110 if locked else 100, 105, 105],
        "High": [101, 101, 110 if locked else 101, 106, 106],
        "Low": [99, 99, 110 if locked else 99, 104, 104],
        "Close": [100, 100, 110 if locked else 100, 105, 105],
    }, index=pd.date_range("2026-11-20", periods=5))


class TaiwanFrictionTests(unittest.TestCase):
    def test_stock_etf_fee_tax_discount_and_slippage(self):
        stock = cost_assumptions("stock", broker_discount=0.6, slippage=0.0005)
        etf = cost_assumptions("etf", broker_discount=0.6, slippage=0.0005)
        self.assertAlmostEqual(stock["commission_each_side"], 0.001425 * 0.6)
        self.assertEqual(stock["buy_cost_rate"], etf["buy_cost_rate"])
        self.assertAlmostEqual(stock["sell_cost_rate"] - etf["sell_cost_rate"], 0.002)
        self.assertEqual(cost_assumptions("stock")["broker_discount"], 1.0)
        with self.assertRaises(ValueError):
            cost_assumptions("etf", broker_discount=1.1)

    def test_limit_lock_checks_both_directions_and_requires_one_price(self):
        self.assertTrue(is_limit_locked({"high": 110, "low": 110}, 100))
        self.assertTrue(is_limit_locked({"max": 90.5, "min": 90.5}, 100))
        self.assertFalse(is_limit_locked({"high": 110, "low": 109}, 100))
        self.assertFalse(is_limit_locked({"high": 105, "low": 105}, 100))
        self.assertFalse(is_limit_locked({"high": 110, "low": 110}, None))

    def test_engine_rejects_locked_next_open_and_tax_only_applies_to_exit(self):
        locked = make_backtest(frame(locked=True), BuyOnce, cost_assumptions("stock")).run()
        self.assertEqual(locked["# Trades"], 0)
        for kind, tax in (("stock", 0.003), ("etf", 0.001)):
            with self.subTest(kind=kind):
                stats = make_backtest(frame(), BuyOnce, cost_assumptions(kind, slippage=0)).run()
                trade = stats["_trades"].iloc[0]
                self.assertEqual(trade["EntryPrice"], 100)
                self.assertEqual(trade["ExitPrice"], 105)
                self.assertAlmostEqual(trade["Commission"], (100 + 105) * 0.001425 + 105 * tax)
