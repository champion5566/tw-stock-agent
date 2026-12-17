"""Post-close research only. Run python -m scripts.recover_intraday YYYY-MM-DD."""
import argparse
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

from collect_asia_intraday import SYMBOLS
from instruments import STOCKS
from intraday_verify import atomic_json, yahoo_minutes
from quote_quality import TW, positive_price
from session_calendar import calendar


def universe():
    # No verified minute feed for TPEx index or TOPIX. A latest quote cannot fill a past bar.
    yield "TAIEX", "^TWII", "XTAI"
    yield "TPEX", None, "XTAI"
    for code, venue in STOCKS.items():
        yield code, code + {"tse": ".TW", "otc": ".TWO"}[venue], "XTAI"
    for region, exchange in (("jp", "XTKS"), ("kr", "XKRX")):
        for name, ticker in SYMBOLS[region].items():
            yield name, None if name == "TOPIX" else ticker, exchange


def grid(day, exchange):
    cal = calendar(exchange)
    tw = calendar("XTAI")
    first, last = tw.session_open(day), tw.session_close(day)
    slots = []
    while first <= last:
        if cal.is_open_on_minute(first) or (exchange == "XTAI" and first == last):
            slots.append(first.to_pydatetime().astimezone(TW))
        first += timedelta(minutes=10)
    return slots


def sample(rows, slots, checked):
    # Match exact minute starts; never substitute another minute or a previous close.
    prices, conflicts = {}, set()
    for stamp, row in rows:
        if stamp.tzinfo is None or stamp not in slots or stamp + timedelta(minutes=1) > checked:
            continue
        price = positive_price(row.get("Close"))
        if price is None:
            continue
        key = stamp.astimezone(TW).strftime("%H:%M")
        if key in prices and prices[key] != price:
            conflicts.add(key)
        prices[key] = price
    return {key: prices[key] for key in sorted(prices.keys() - conflicts)}, sorted(conflicts)


def recover(day, checked, load=yahoo_minutes, symbols=None):
    tw = calendar("XTAI")
    if checked.tzinfo is None or not tw.is_session(day) or checked < tw.session_close(day):
        raise ValueError("Requires a completed XTAI session and a timezone-aware clock")
    grids = {key: grid(day, key) for key in ("XTAI", "XTKS", "XKRX")}
    results = {}
    sources = universe() if symbols is None else symbols
    for name, ticker, exchange in sources:
        slots = grids[exchange]
        item = results[name] = {"ticker": ticker, "exchange": exchange, "expected": len(slots)}
        try:
            rows = load(ticker, day) if ticker and slots else ()
            prices, conflicts = sample(rows, slots, checked)
        except Exception as exc:
            item["error_type"] = type(exc).__name__
            prices, conflicts = {}, []
        missing = [s.strftime("%H:%M") for s in slots if prices.get(s.strftime("%H:%M")) is None]
        status = ("CLOSED" if not slots else "NO_VERIFIED_FEED" if not ticker else
                  "ERROR" if "error_type" in item else "EMPTY" if not prices else
                  "PARTIAL" if missing else "COMPLETE")
        item.update(status=status, recovered=len(prices), minute_closes=prices,
                    missing=missing, conflicts=conflicts)
    return {"recovered": sum(r["recovered"] for r in results.values()),
            "expected": sum(r["expected"] for r in results.values()),
            "day": day, "timezone": "Asia/Taipei", "source": "Yahoo Finance 1m unadjusted",
            "evidence_grade": "RETROSPECTIVE_ONLY", "formal_sample_eligible": False,
            "is_live": False, "slot_definition": "Minute start, not quote availability or delivery",
            "symbols": results}


def save(result, checked):
    digest = sha256(json.dumps(result, sort_keys=True, allow_nan=False).encode()).hexdigest()
    path = Path("out/adhoc/intraday-history") / result["day"] / (digest + ".json")
    if not path.exists():
        atomic_json(path, {**result, "retrieval_started_at": checked.isoformat(),
                           "retrieval_finished_at": datetime.now(TW).isoformat()})
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=date.fromisoformat)
    args = parser.parse_args()
    started = datetime.now(TW)
    result = recover(args.day.isoformat(), started)
    for name, item in result["symbols"].items():
        print(name, item["status"], item["recovered"], "/", item["expected"])
    print(save(result, started))
    if not result["recovered"]:
        raise SystemExit("No recoverable observations")
