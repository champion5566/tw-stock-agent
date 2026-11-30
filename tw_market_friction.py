"""Taiwan cash equity research costs and conservative daily-bar fill limits."""
from math import isfinite

BROKER_FEE_RATE = 0.001425
SELL_TAX_RATES = {"stock": 0.003, "etf": 0.001}
ETF_SYMBOLS = {"0050", "006208", "00631L"}


def cost_assumptions(instrument_type, broker_discount=1.0, slippage=0.001):
    tax = SELL_TAX_RATES[instrument_type]
    if not 0 <= broker_discount <= 1 or not 0 <= slippage < 1:
        raise ValueError("Broker discount must be in [0, 1] and slippage in [0, 1)")
    fee = BROKER_FEE_RATE * broker_discount
    return {"instrument_type": instrument_type, "broker_fee_rate": BROKER_FEE_RATE,
            "broker_discount": broker_discount, "commission_each_side": fee,
            "sell_tax_rate": tax, "slippage_each_side": slippage,
            "buy_cost_rate": fee + slippage, "sell_cost_rate": fee + tax + slippage}


def is_limit_locked(bar, previous_close):
    """Flag a one-price bar within or beyond 0.5 percentage points of ±10%."""
    try:
        high = float(bar.get("high", bar.get("max")))
        low = float(bar.get("low", bar.get("min")))
        previous = float(previous_close)
    except (TypeError, ValueError, OverflowError):
        return False
    return (all(isfinite(x) and x > 0 for x in (high, low, previous))
            and high == low and abs(high - previous) >= previous * 0.095)
