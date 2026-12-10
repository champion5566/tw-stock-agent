"""Screen a supplied Taiwan stock universe using completed FinMind daily sessions."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
import json
import re
from statistics import mean

from market_sources import FINMIND_URL, finmind
from quote_quality import TW
from session_calendar import calendar
from stock_metrics import flows

PRICE = "TaiwanStockPrice"
INSTITUTIONAL = "TaiwanStockInstitutionalInvestorsBuySellWide"
STOCK_INFO = "TaiwanStockInfo"
ASSUMPTIONS = {
    "turnover_twd": 500_000_000,
    "volume_lots": 3_000,
    "amplitude_sessions": 5,
    "average_amplitude_pct": 3,
    "flow_lookback_sessions": 3,
    "volume_average_windows": [5, 20],
    "consecutive_buy_sessions": 2,
    "min_industry_members": 2,
    "large_gain_pct": 9.5,
    "exceptional_volume_ratio_5d": 2,
    "upper_wick_range_fraction": 0.5,
}
RESTRICTION_GAPS = ["DISPOSITION_UNVERIFIED", "FULL_DELIVERY_UNVERIFIED"]


def numeric(value, *, positive=False):
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        return None
    return result if result.is_finite() and (result > 0 if positive else result >= 0) else None


def by_session(rows, symbol, sessions):
    """Withhold conflicting duplicate rows and dates outside the requested calendar."""
    indexed = {}
    conflicted = set()
    for row in rows:
        if not isinstance(row, dict) or row.get("stock_id") != symbol:
            continue
        day = row.get("date")
        if not isinstance(day, str) or day not in sessions:
            continue
        if day in indexed and indexed[day] != row:
            conflicted.add(day)
        indexed[day] = row
    return {day: row for day, row in indexed.items() if day not in conflicted}


def industry_for(rows, symbol, trade_date):
    applicable = [
        row for row in rows
        if isinstance(row, dict) and row.get("stock_id") == symbol
        and row.get("type") in ("twse", "tpex")
        and isinstance(row.get("date"), str) and row["date"] <= trade_date
    ]
    if not applicable:
        return None
    source_date = max(row["date"] for row in applicable)
    categories = (row.get("industry_category") for row in applicable if row["date"] == source_date)
    specific = {name.strip() for name in categories
                if isinstance(name, str) and name.strip() and name.strip() != "電子工業"}
    if len(specific) != 1:
        return None
    return {"name": specific.pop(), "source_date": source_date}


def any_confirmed(checks):
    if any(check is True for check in checks):
        return True
    return None if None in checks else False


def screen_stock(sessions, prices, institutions):
    """Evaluate one symbol over exact exchange sessions, newest completed session last."""
    def price(index, key):
        row = prices.get(sessions[index], {})
        return numeric(row.get(key), positive=key not in ("Trading_Volume", "Trading_money"))

    def volume_ratio(index, window):
        volume = price(index, "Trading_Volume")
        baseline = [price(i, "Trading_Volume") for i in range(index - window, index)]
        if volume is None or None in baseline or sum(baseline) <= 0:
            return None
        return volume * window / sum(baseline)

    def amplitude(index):
        high, low, prev = price(index, "max"), price(index, "min"), price(index - 1, "close")
        if None in (high, low, prev) or high < low:
            return None
        return (high - low) * 100 / prev

    p = ASSUMPTIONS
    turnover, volume = price(-1, "Trading_money"), price(-1, "Trading_Volume")
    liquidity = [
        turnover >= p["turnover_twd"] if turnover is not None else None,
        volume >= p["volume_lots"] * 1000 if volume is not None else None,
    ]
    amplitudes = [amplitude(index) for index in range(-p["amplitude_sessions"], 0)]
    avg_amplitude = mean(amplitudes) if None not in amplitudes else None
    volume_up_days = []
    unknown_volume_signal = False
    for index in range(-p["flow_lookback_sessions"], 0):
        close, opening = price(index, "close"), price(index, "open")
        ratios = [volume_ratio(index, n) for n in p["volume_average_windows"]]
        if None in (close, opening):
            unknown_volume_signal = True
        elif close > opening:
            if any(ratio is not None and ratio > 1 for ratio in ratios):
                volume_up_days.append(sessions[index])
            elif None in ratios:
                unknown_volume_signal = True

    net_keys = ("foreign_net_shares", "trust_net_shares", "dealer_net_shares")
    recent = [flows(institutions.get(day, {})) for day in sessions[-p["consecutive_buy_sessions"]:]]
    buyers = []
    unknown_institutional_signal = False
    for key in net_keys:
        nets = [None if key == "dealer_net_shares" and row["dealer_components_conflict"]
                else row[key] for row in recent]
        if all(net is not None and net > 0 for net in nets):
            buyers.append(key)
        elif None in nets and not any(net is not None and net <= 0 for net in nets):
            unknown_institutional_signal = True

    flags = []
    gaps = []
    previous, close = price(-2, "close"), price(-1, "close")
    opening, high, low = price(-1, "open"), price(-1, "max"), price(-1, "min")
    gain = (close - previous) * 100 / previous if None not in (previous, close) else None
    wick = ((high - max(opening, close)) / (high - low)
            if None not in (opening, high, low, close) and low <= min(opening, close)
            and max(opening, close) <= high and high > low else None)
    ratio = volume_ratio(-1, p["volume_average_windows"][0])
    risk_reasons = []
    if gain is not None and gain >= Decimal(str(p["large_gain_pct"])):
        risk_reasons.append("LARGE_CLOSE_GAIN")
    if (wick is not None and ratio is not None and ratio >= p["exceptional_volume_ratio_5d"]
            and wick >= Decimal(str(p["upper_wick_range_fraction"]))):
        risk_reasons.append("EXCEPTIONAL_VOLUME_UPPER_WICK")
    if risk_reasons:
        flags.append("HIGH_OVERNIGHT_SELL_RISK")
    if gain is None or (high != low and (wick is None or ratio is None)):
        gaps.append("OVERNIGHT_RISK_INCOMPLETE")

    checks = {
        "liquidity": any_confirmed(liquidity),
        "amplitude": avg_amplitude >= p["average_amplitude_pct"] if avg_amplitude is not None else None,
        "flow_in": any_confirmed([True if volume_up_days else None if unknown_volume_signal else False,
                                  True if buyers else None if unknown_institutional_signal else False]),
    }
    gaps.extend(f"{key.upper()}_UNVERIFIED" for key, passed in checks.items() if passed is None)
    return {
        "checks": checks,
        "metrics": {
            "turnover_twd": int(turnover) if turnover is not None else None,
            "volume_shares": int(volume) if volume is not None else None,
            "average_amplitude_pct": float(avg_amplitude) if avg_amplitude is not None else None,
            "previous_session_gain_pct": float(gain) if gain is not None else None,
        },
        "flow_evidence": {"volume_up_days": volume_up_days, "consecutive_net_buyers": buyers},
        "risk_flags": flags,
        "risk_reasons": risk_reasons,
        "data_gaps": gaps,
    }


def run_screen(symbols, trade_date, *, fetch=finmind):
    cal = calendar("XTAI")
    if not cal.is_session(trade_date.isoformat()):
        raise ValueError("trade_date must be an XTAI session")
    previous = cal.previous_session(trade_date.isoformat())
    # There are up to 20 baseline sessions before the earliest of three signal days.
    count = max(ASSUMPTIONS["volume_average_windows"]) + ASSUMPTIONS["flow_lookback_sessions"]
    sessions = [stamp.date().isoformat() for stamp in cal.sessions_in_range(
        trade_date - timedelta(days=90), previous)[-count:]]
    end = sessions[-1]
    provider_errors = {}

    def fetch_rows(dataset, symbol, start, stop):
        try:
            return fetch(dataset, symbol, start, stop)
        except (OSError, ValueError) as exc:
            provider_errors.setdefault(symbol or "universe", {})[dataset] = type(exc).__name__
            return []

    info = fetch_rows(STOCK_INFO, "", "", "")
    groups = defaultdict(list)
    securities = {}
    for symbol in sorted(set(symbols)):
        industry = industry_for(info, symbol, trade_date.isoformat())
        prices = by_session(fetch_rows(PRICE, symbol, sessions[0], end), symbol, sessions)
        institutional_dates = sessions[-ASSUMPTIONS["consecutive_buy_sessions"]:]
        institutions = by_session(fetch_rows(INSTITUTIONAL, symbol, institutional_dates[0], end),
                                  symbol, institutional_dates)
        result = screen_stock(sessions, prices, institutions)
        result["industry"] = industry
        result["data_gaps"].extend(RESTRICTION_GAPS)
        if industry is None:
            result["data_gaps"].append("INDUSTRY_UNVERIFIED")
        if False in result["checks"].values():
            result["status"] = "REJECTED"
        elif industry is None or None in result["checks"].values():
            result["status"] = "DATA_GAP"
        else:
            result["status"] = "SINGLETON"
            groups[industry["name"]].append(symbol)
        securities[symbol] = result

    candidate_groups = {}
    for industry, members in sorted(groups.items()):
        if len(members) >= ASSUMPTIONS["min_industry_members"]:
            candidate_groups[industry] = {"status": "DATA_GAP", "members": members,
                                          "data_gaps": RESTRICTION_GAPS}
            for symbol in members:
                securities[symbol]["status"] = "PROVISIONAL_CANDIDATE"
    return {
        "strategy": "daytrade-flow-in-v0.1",
        "calibration": "ASSUMPTION",
        "status": "DATA_GAP",
        "trade_date": trade_date.isoformat(),
        "previous_session": end,
        "provider": FINMIND_URL,
        "assumptions": ASSUMPTIONS,
        "data_gaps": RESTRICTION_GAPS,
        "provider_errors": provider_errors,
        "candidate_groups": candidate_groups,
        "securities": securities,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trade-date", type=date.fromisoformat, default=datetime.now(TW).date())
    parser.add_argument("symbols", nargs="+", help="Public four-digit TWSE/TPEx common stock codes")
    args = parser.parse_args()
    if any(not re.fullmatch(r"[1-9][0-9]{3}", symbol) for symbol in args.symbols):
        parser.error("symbols must be four-digit common stock codes")
    if args.trade_date > datetime.now(TW).date():
        parser.error("trade_date cannot be later than today in Taipei")
    try:
        result = run_screen(args.symbols, args.trade_date)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
