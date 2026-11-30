"""As-of factor cards from public snapshots. Missing observations stay null."""
import argparse
from datetime import date
import json
from pathlib import Path
from statistics import mean

from instruments import REPORT_STOCKS, WATCH_STOCKS
from stock_metrics import delta, flows, metrics, number, rows_to


def history(stock, section, target):
    item = stock.get(section) or {}
    return rows_to(item, target)


def positive(value):
    value = number(value)
    return value if value is not None and value > 0 else None


def window_closes(rows, n):
    values = [positive(row.get("close")) for row in rows[-n:]]
    return values if len(values) == n and None not in values else None


def change(current, base):
    return (current / base - 1) * 100 if current is not None and base else None


def atr(rows):
    window = rows[-15:]
    if len(window) != 15:
        return None
    ranges = []
    for previous, bar in zip(window, window[1:]):
        reference = positive(previous.get("close"))
        high, low = positive(bar.get("max")), positive(bar.get("min"))
        close = positive(bar.get("close"))
        if None in (reference, high, low, close) or not low <= close <= high:
            return None
        ranges.append(max(high - low, abs(high - reference), abs(low - reference)))
    return mean(ranges)


def regime(card):
    trend, strength, volume, chip = (card[key] for key in ("trend", "relative_strength", "volume_price", "chip_flow"))
    clv, ratio = volume["close_location_value"], volume["volume_ratio_20d"]
    net, margin = chip["inst_net_5d_shares"], chip["margin_change_5d_pct"]
    rs = strength["rs_vs_0050_20d_pct"]
    risks = []
    if ratio is not None and ratio >= 1.5 and clv is not None and clv < 0.35:
        risks.append("20-day volume ratio >= 1.5 and CLV < 0.35")
    if net is not None and net < 0 and margin is not None and margin >= 5:
        risks.append("Institutions sold net over five sessions while margin grew at least 5%")
    if risks:
        return "DISTRIBUTION_RISK", risks
    if trend["ma_alignment"] == "BULL" and rs is not None and rs > 0 and net is not None and net > 0:
        return "UPTREND_CHIP_ACCUMULATION", ["Price > SMA20 > SMA60, positive 20-day relative strength and 5-day institutional inflow"]
    near = trend["close_vs_sma20_pct"]
    flow_ratio = chip["inst_net_5d_vol_ratio"]
    if (trend["sma20_above_sma60"] and trend["close_vs_sma60_pct"] > 0
            and near is not None and abs(near) <= 2
            and net is not None and (net >= 0 or (flow_ratio is not None and flow_ratio >= -0.01))):
        return "PULLBACK_WATCH", ["Within 2% of SMA20 above SMA60, institutional outflow no more than 1% of volume"]
    if trend["ma_alignment"] == "BEAR" and rs is not None and rs < 0:
        return "WEAK_UNDERPERFORM", ["Price < SMA20 < SMA60 and negative 20-day relative strength"]
    return "NEUTRAL", ["Available inputs do not establish a named setup"]


def factor_card(stock, benchmark_rows, target):
    rows = history(stock, "daily_ohlcv", target)
    current = rows[-1] if rows and rows[-1]["date"] == target else {}
    close = positive(current.get("close"))
    fast, slow = (window_closes(rows, n) if close is not None else None for n in (20, 60))
    sma20, sma60 = (mean(values) if values else None for values in (fast, slow))
    alignment = "INSUFFICIENT"
    above = None
    if None not in (close, sma20, sma60):
        above = sma20 > sma60
        alignment = "BULL" if close > sma20 > sma60 else "BEAR" if close < sma20 < sma60 else "MIXED"

    relative = {}
    for n in (5, 20):
        own, base = window_closes(rows, n + 1), window_closes(benchmark_rows, n + 1)
        same = [r["date"] for r in rows[-n-1:]] == [r["date"] for r in benchmark_rows[-n-1:]]
        relative[f"rs_vs_0050_{n}d_pct"] = (change(own[-1], own[0]) - change(base[-1], base[0])
                                          if current and own and base and same else None)

    daily_metrics = metrics(stock, target)
    high, low = positive(current.get("max")), positive(current.get("min"))
    clv = ((close - low) / (high - low)
           if None not in (close, high, low) and low <= close <= high and high > low else None)

    days = [r["date"] for r in rows[-5:]] if current and len(rows) >= 5 else []
    flows_by_day = {r["date"]: flows(r) for r in history(stock, "institutional", target)}
    flow_window = [flows_by_day.get(day, {}) for day in days]
    chip = {}
    for key, source in (("inst", "total_net_shares"), ("foreign", "foreign_net_shares"), ("trust", "trust_net_shares")):
        values = [r.get(source) for r in flow_window]
        chip[f"{key}_net_5d_shares"] = sum(values) if len(values) == 5 and None not in values else None
    volumes = [number(r.get("Trading_Volume")) for r in rows[-5:]] if days else []
    net = chip["inst_net_5d_shares"]
    chip["inst_net_5d_vol_ratio"] = (net / sum(volumes) if net is not None and
                                    None not in volumes and min(volumes) >= 0 and sum(volumes) > 0 else None)
    margin = {r["date"]: r for r in history(stock, "margin", target)}
    credit = [margin.get(day, {}) for day in days]
    changes = [delta(r, "MarginPurchaseTodayBalance", "MarginPurchaseYesterdayBalance") for r in credit]
    margin_change = sum(changes) if len(changes) == 5 and None not in changes else None
    initial_margin = positive(credit[0].get("MarginPurchaseYesterdayBalance")) if credit else None
    chip["margin_change_5d"] = margin_change
    chip["margin_change_5d_pct"] = (100 * margin_change / initial_margin
                                    if margin_change is not None and initial_margin else None)

    atr14 = atr(rows) if close is not None else None
    atr_pct = 100 * atr14 / close if atr14 is not None else None
    stop_pct = 2 * atr_pct if atr_pct is not None else None
    card = {
        "source_date": current.get("date"), "bars_available": len(rows),
        "trend": {"close_vs_sma20_pct": change(close, sma20), "close_vs_sma60_pct": change(close, sma60),
                  "sma20_above_sma60": above, "ma_alignment": alignment},
        "relative_strength": relative,
        "volume_price": {"volume_ratio_5d": daily_metrics["volume_ratio_5d"],
                         "volume_ratio_20d": daily_metrics["volume_ratio_20d"], "close_location_value": clv},
        "chip_flow": chip,
        "volatility_risk": {"atr14": atr14, "atr14_pct": atr_pct,
                            "stop_ref_2atr": close - 2 * atr14 if atr14 is not None else None,
                            "stop_distance_pct": stop_pct,
                            "risk_1pct_max_weight_pct": min(25.0, 100 / stop_pct) if stop_pct else None,
                            "research_reference_only": True},
    }
    card["setup_regime"], card["reasons"] = regime(card)
    return card


def factor_cards(stocks, target):
    target = date.fromisoformat(target).isoformat()
    benchmark = history(stocks.get("0050", {}), "daily_ohlcv", target)
    return {code: factor_card(stocks.get(code, {}), benchmark, target) for code in (*REPORT_STOCKS, *WATCH_STOCKS)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--as-of", help="Completed Taiwan trading session (YYYY-MM-DD)")
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
    target = args.as_of or snapshot.get("target_session_date") or snapshot.get("trade_date_requested")
    if not target:
        parser.error("Snapshot has no target session date; supply --as-of")
    print(json.dumps(factor_cards(snapshot.get("stocks", {}), target), ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
