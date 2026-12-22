"""Deterministic research feature ledger. No LLM guesses, no trading orders.

Outputs timestamped, auditable *hypotheses* and data coverage, not backtested alpha.
"""
import hashlib
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from factor_scoring import factor_cards, qualified_factor_stocks, snapshot_clock, snapshot_factor_session
from session_calendar import calendar
from snapshot_io import evening_output_slot

TZ = ZoneInfo("Asia/Taipei")
WATCH = {"2330": "台積電", "0050": "元大台灣50", "5483": "中美晶",
         "3707": "漢磊", "2313": "華通", "2367": "燿華", "3491": "昇達科",
         "006208": "富邦台50", "00631L": "元大台灣50正2"}


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def analyze(stock):
    q = stock.get("mcp_quote", {})
    d = stock.get("daily_ohlcv", {})
    history = d.get("history") or []
    bars = []
    for row in history:
        close = number(row.get("close"))
        volume = number(row.get("Trading_Volume"))
        if close is not None and volume is not None:
            bars.append((row.get("date"), close, volume))
    latest = bars[-1] if bars else None
    prev = bars[-2] if len(bars) > 1 else None
    prior_vols = [x[2] for x in bars[-21:-1]]
    features = {
        "quote_status": q.get("status"), "quote_source_date": q.get("source_date"),
        "daily_status": d.get("status"), "daily_source_date": d.get("source_date"),
        "bars_available": len(bars), "latest_close": latest[1] if latest else None,
        "latest_volume_shares": latest[2] if latest else None,
        "previous_close": prev[1] if prev else None,
        "one_day_return_pct": (round((latest[1] / prev[1] - 1) * 100, 3)
                               if latest and prev and prev[1] else None),
        "volume_ratio_20d": (round(latest[2] / (sum(prior_vols) / len(prior_vols)), 3)
                             if latest and prior_vols and sum(prior_vols) else None),
        "close_vs_sma20_pct": (round((latest[1] / (sum(x[1] for x in bars[-20:]) / 20) - 1) * 100, 3)
                               if latest and len(bars) >= 20 else None),
        "institutional_status": stock.get("institutional", {}).get("status"),
        "institutional_source_date": stock.get("institutional", {}).get("source_date"),
        "margin_status": stock.get("margin", {}).get("status"),
        "margin_source_date": stock.get("margin", {}).get("source_date"),
    }
    return features


def main():
    now = datetime.now(TZ)
    date = now.date().isoformat()
    slot = os.environ.get("REPORT_SLOT", "evening")
    path = Path(os.getenv("SOURCE_SNAPSHOT", str(Path("out") / date / (slot + ".json"))))
    date = path.parent.name
    if not path.exists():
        raise SystemExit("Missing input market snapshot")
    source_bytes = path.read_bytes()
    market = json.loads(source_bytes)
    if "target_session_date" in market:
        raise SystemExit("Expected raw collected market snapshot; use factor_scoring.py for canonical reports")
    slot = evening_output_slot(market, date, slot, now)
    target = snapshot_factor_session(market) if market.get("trade_date_requested") == date else None
    # A file or slot mismatch is not a valid research observation.
    if market.get("slot") != ("evening" if slot == "evening-manual" else slot):
        target = None
    stocks = qualified_factor_stocks(market, target)
    features = {code: analyze(stocks.get(code, {})) for code in WATCH}
    started = snapshot_clock(market, "fetched_at_taipei")
    completed = snapshot_clock(market, "collection_completed_at_taipei")
    research_timing = "UNVERIFIED"
    if slot == "morning" and target and started and completed and started <= completed <= now:
        cutoff = calendar("XTAI").session_open(date).to_pydatetime()
        research_timing = "PREOPEN_GENERATED" if now < cutoff else "POST_OPEN_OR_REPLAY"
    cards = factor_cards(stocks, target)
    coverage = {
        "stocks_total": len(features),
        "daily_ohlcv_available": sum(x["latest_close"] is not None for x in features.values()),
        "institutional_current_day": sum(x["institutional_source_date"] == date for x in features.values()),
        "margin_current_day": sum(x["margin_source_date"] == date for x in features.values()),
        "daily_ohlcv_factor_as_of": sum(bool(stocks.get(code, {}).get("daily_ohlcv", {}).get("data"))
                                       for code in WATCH),
        "institutional_factor_as_of": sum(bool(stocks.get(code, {}).get("institutional", {}).get("data"))
                                         for code in WATCH),
        "margin_factor_as_of": sum(bool(stocks.get(code, {}).get("margin", {}).get("data"))
                                  for code in WATCH),
        "factor_cards_available": sum(card["source_date"] is not None for card in cards.values()),
        "factor_cards_sma60_available": sum(card["trend"]["close_vs_sma60_pct"] is not None
                                            for card in cards.values()),
    }
    hypotheses = []
    for code, f in features.items():
        # Never call an old close a real-time signal.
        if f["daily_source_date"] != date or f["daily_status"] != "PASS":
            continue
        ret, vol = f["one_day_return_pct"], f["volume_ratio_20d"]
        if ret is None or vol is None:
            continue
        if ret >= 2 and vol >= 1.5:
            label = "PRICE_VOLUME_EXPANSION"
            rationale = "當日漲幅>=2%，成交量>=過去20交易日均量1.5倍"
        elif ret <= -2 and vol >= 1.5:
            label = "SELL_PRESSURE_ALERT"
            rationale = "當日跌幅<=-2%，成交量>=過去20交易日均量1.5倍"
        else:
            continue
        hypotheses.append({
            "id": date.replace("-", "") + "-" + slot + "-" + code,
            "status": "UNTESTED", "label": label, "code": code, "name": WATCH[code],
            "observed_on": date, "return_pct": ret, "volume_ratio_20d": vol,
            "basis": rationale, "invalidation": "下一交易日觀察是否反轉；不構成買賣指令",
            "verify_on": "NEXT_TRADING_SESSION",
            "warning": "研究假設，尚無樣本外勝率、交易成本或統計顯著性證據",
        })
    output = {
        "schema_version": "research-v1", "created_at_taipei": now.isoformat(),
        "slot": slot, "source_snapshot": str(path.relative_to("out")),
        "trade_date": date, "coverage": coverage, "features": features,
        "factor_as_of": target, "source_snapshot_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "source_collection_completed_at": completed.isoformat() if completed else None,
        "research_timing": research_timing, "formal_sample_eligible": False,
        "publication_evidence": "NOT_CHECKED",
        "hypotheses": hypotheses,
        "factor_cards": cards,
        "methodology": "歷史收盤與20日量比，僅當同日資料PASS時發出假設；沒有假設也正常。",
        "disclaimer": "NOT_BACKTESTED; NOT_TRADING_ADVICE; no claims of alpha",
    }
    dest = Path("out") / date / ("research-" + slot + ".json")
    dest.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("RESEARCH_RESULT", json.dumps({"path": str(dest), "coverage": coverage,
                                          "hypotheses": len(hypotheses)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
