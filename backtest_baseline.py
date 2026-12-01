"""Research-only baseline using the community-maintained backtesting.py engine.

Predeclared SMA20/60 crossover, next-bar orders, transaction costs,
chronological holdout and a buy-and-hold comparator. Never trades live.
"""
import json
import os
from datetime import datetime
from functools import partial
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from backtesting import Backtest, Strategy
from backtesting.backtesting import _Broker

from snapshot_io import evening_output_slot
from tw_market_friction import ETF_SYMBOLS, cost_assumptions, is_limit_locked

TZ = ZoneInfo("Asia/Taipei")
MIN_BARS = 120
SPREAD = 0.0  # Slippage is charged on both sides through commission instead.


def sma(arr, n):
    return pd.Series(arr).rolling(n).mean().to_numpy()


class SMA2060(Strategy):
    start_date = None

    def init(self):
        self.fast = self.I(sma, self.data.Close, 20)
        self.slow = self.I(sma, self.data.Close, 60)

    def next(self):
        if self.start_date is not None and self.data.index[-1] < self.start_date:
            return
        if np.isnan(self.fast[-1]) or np.isnan(self.slow[-1]):
            return
        if self.fast[-2] <= self.slow[-2] and self.fast[-1] > self.slow[-1]:
            if not self.position:
                self.buy()
        elif self.fast[-2] >= self.slow[-2] and self.fast[-1] < self.slow[-1]:
            if self.position:
                self.position.close()


def prepare(rows):
    frame = pd.DataFrame(rows)
    if frame.empty or "date" not in frame:
        return None
    rename = {"open": "Open", "max": "High", "min": "Low",
              "close": "Close", "Trading_Volume": "Volume"}
    required = list(rename)
    if any(col not in frame.columns for col in required):
        return None
    frame = frame[["date"] + required].rename(columns=rename)
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    for col in rename.values():
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame = frame.dropna().drop_duplicates("date", keep="last").sort_values("date")
    frame = frame.set_index("date")
    frame = frame[(frame["Close"] > 0) & (frame["Open"] > 0)
                  & (frame["High"] >= frame["Low"])]
    return frame


class TaiwanCashBroker(_Broker):
    """Fill guard and sell-only tax for the existing long-only engine."""

    def __init__(self, *, sell_tax_rate, **kwargs):
        super().__init__(**kwargs)
        self.sell_tax_rate = sell_tax_rate

    def _process_orders(self):
        if len(self._data) > 1 and is_limit_locked(
            {"high": self._data.High[-1], "low": self._data.Low[-1]}, self._data.Close[-2]
        ):
            # This baseline submits only next-open market orders. Cancel on
            # the attempted execution bar rather than looking ahead at signal time.
            self.orders.clear()
            return
        super()._process_orders()

    def _close_trade(self, trade, price, time_index):
        super()._close_trade(trade, price, time_index)
        # backtesting calls its commission callback with the original trade
        # size on both legs, so a signed callback can't distinguish a sale.
        tax = abs(trade.size) * price * self.sell_tax_rate
        self._cash -= tax
        self.closed_trades[-1]._commissions += tax


def make_backtest(frame, strategy, costs):
    bt = Backtest(frame, strategy, cash=1_000_000, commission=costs["buy_cost_rate"],
                  spread=SPREAD, trade_on_close=False, exclusive_orders=True, finalize_trades=True)
    bt._broker = partial(TaiwanCashBroker, **bt._broker.keywords, sell_tax_rate=costs["sell_tax_rate"])
    return bt


def score(frame, start_date=None, costs=None):
    class DatedStrategy(SMA2060):
        pass
    DatedStrategy.start_date = start_date
    bt = make_backtest(frame, DatedStrategy, costs or cost_assumptions("stock"))
    s = bt.run()
    return {
        "return_pct": round(float(s["Return [%]"]), 3),
        "buy_hold_return_pct": round(float(s["Buy & Hold Return [%]"]), 3),
        "max_drawdown_pct": round(float(s["Max. Drawdown [%]"]), 3),
        "trades": int(s["# Trades"]),
        "win_rate_pct": (round(float(s["Win Rate [%]"]), 3)
                         if pd.notna(s["Win Rate [%]"]) else None),
    }


def main():
    now = datetime.now(TZ)
    date, slot = now.date().isoformat(), os.getenv("REPORT_SLOT", "evening")
    src = Path(os.getenv("SOURCE_SNAPSHOT", str(Path("out") / date / (slot + ".json"))))
    date = src.parent.name
    if not src.exists():
        raise SystemExit("Missing dated market input")
    market = json.loads(src.read_text(encoding="utf-8"))
    slot = evening_output_slot(market, date, slot, now)
    stocks = market.get("stocks", {})
    costs_by_type = {kind: cost_assumptions(kind) for kind in ("stock", "etf")}
    output = {
        "schema_version": "backtest-baseline-v1",
        "created_at_taipei": now.isoformat(),
        "slot": slot,
        "library": "backtesting.py", "strategy": "SMA20_60_LONG_ONLY",
        "execution": "signals on close, market order next bar open; no lookahead",
        "cost_assumptions": {"commission_each_side": costs_by_type["stock"]["commission_each_side"],
                             "spread": SPREAD, **costs_by_type,
                             "note": "Cash swing rates; slippage charged on both sides. One-price limit bars cancel fills."},
        "minimum_bars": MIN_BARS, "holdout_fraction": 0.30,
        "status": "EXPLORATORY_ONLY", "stocks": {},
        "warnings": ["No parameter optimization or statistical significance claims.",
                     "Corporate actions, dividends, minimum fees and survivorship effects not modeled.",
                     "Holdout is chronological but remains exploratory with limited history."],
    }
    for code, stock in stocks.items():
        rows = stock.get("daily_ohlcv", {}).get("history") or []
        frame = prepare(rows)
        n = 0 if frame is None else len(frame)
        if n < MIN_BARS:
            output["stocks"][code] = {"status": "INSUFFICIENT_HISTORY", "bars": n}
            continue
        cut = int(n * 0.70)
        # A fair holdout starts both the strategy and buy-and-hold at the
        # SAME first holdout session. Pre-holdout bars warm indicators only.
        train = frame.iloc[:cut]
        holdout = frame.iloc[cut:]
        warmup = frame.iloc[max(0, cut - 65):]
        if len(holdout) < 30 or len(warmup) < 60:
            output["stocks"][code] = {"status": "INSUFFICIENT_HOLDOUT", "bars": n}
            continue
        try:
            costs = costs_by_type["etf" if code in ETF_SYMBOLS else "stock"]
            in_sample = score(train, costs=costs)
            # Full-history engine allows pre-holdout indicator warmup. Its
            # return must NOT be presented as comparable holdout performance.
            # Instead evaluate holdout on its own with the same 60-bar
            # warmup, then calculate equity only over holdout timestamps.
            class HoldoutStrategy(SMA2060):
                start_date = frame.index[cut]
            stats = make_backtest(frame, HoldoutStrategy, costs).run()
            equity = stats["_equity_curve"]["Equity"]
            # No orders before holdout; cash remains unchanged until first
            # eligible next-bar fill. Holdout end/start equity is comparable.
            start_equity = 1_000_000.0
            end_equity = float(equity.iloc[-1])
            strategy_return = (end_equity / start_equity - 1) * 100
            bh_return = (float(holdout["Close"].iloc[-1]) /
                         float(holdout["Close"].iloc[0]) - 1) * 100
            holdout_curve = equity.loc[frame.index[cut]:]
            dd = (holdout_curve / holdout_curve.cummax() - 1).min() * 100
            trades = stats["_trades"]
            # Trade count is not evidence of statistical significance.
            output["stocks"][code] = {
                "status": "EXPLORATORY_ONLY", "bars": n,
                "train_end": str(train.index[-1].date()),
                "holdout_start": str(holdout.index[0].date()),
                "holdout_end": str(holdout.index[-1].date()),
                "in_sample": in_sample,
                "holdout": {
                    "return_pct": round(strategy_return, 3),
                    "buy_hold_return_pct": round(bh_return, 3),
                    "excess_return_pct_points": round(strategy_return - bh_return, 3),
                    "max_drawdown_pct": round(float(dd), 3),
                    "trades": int(len(trades)),
                    "win_rate_pct": (round(float((trades["PnL"] > 0).mean() * 100), 3)
                                     if len(trades) else None),
                },
                "caution": "Same holdout dates for both returns. SMA warmed on prior sessions; one or few trades cannot establish alpha.",
            }
        except Exception as exc:
            output["stocks"][code] = {"status": "ERROR", "bars": n, "error_type": type(exc).__name__}
    dst = Path("out") / date / ("backtest-" + slot + ".json")
    dst.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("BACKTEST_BASELINE", str(dst),
          {k: v["status"] for k, v in output["stocks"].items()})


if __name__ == "__main__":
    main()
