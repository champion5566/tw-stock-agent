"""Read-only scheduled Asian market observations, outside report publishing."""
from datetime import datetime, time

from collect_cross_market import ASSETS, observe
from collect_intraday import mis
from intraday_verify import taiex_usable, taipei, yahoo_taiex
from quote_quality import TW, quote_status
from regional_quotes import JP_CODES, japan_quote, naver_world, select_regional
from session_calendar import calendar
from snapshot_io import write_snapshot

SYMBOLS = {region: {**ASSETS[region]["indices"], **ASSETS[region]["semiconductors"]}
           for region in ("jp", "kr")}


def scheduled_window(now):
    return (time(9) <= now.time() <= time(13, 39)
            and calendar("XTAI").is_session(now.date().isoformat()))


def regional(ticker, clock, load=observe):
    try:
        bar = load(ticker)
        if bar["status"] != "PASS":
            return bar
        timestamp = datetime.fromisoformat(bar["latest_bar_at_taipei"])
        current = clock()
        status = ("NO_TIMESTAMP" if timestamp.tzinfo is None else "FUTURE_TIMESTAMP"
                  if timestamp > current else quote_status(bar["price"], timestamp, current))
        return {**bar, "status": status,
                "is_live": False}
    except Exception as exc:
        return {"ticker": ticker, "status": "ERROR", "error_type": type(exc).__name__}


def actual_topix(checked):
    candidates = []
    for fetch, code in ((japan_quote, JP_CODES["TOPIX"]), (naver_world, ".TOPX")):
        try:
            candidates.append(fetch(code, checked))
        except Exception as exc:
            candidates.append({"status": "ERROR", "error_type": type(exc).__name__})
    selected = select_regional(candidates[0], candidates[1], checked)
    if selected["status"] in ("PASS", "DELAYED_REFERENCE"):
        # Regional quote feeds are observations, even when their timestamp meets
        # the freshness window. Preserve the provider clock and declared delay.
        selected["status"] = "DELAYED_REFERENCE"
        selected["regional_selection"]["selection_status"] = "DELAYED_REFERENCE"
    return {"source": None, "trade_time": None, "provider_delay_minutes": None,
            **selected, "is_live": False}


def index_preview(primary, clock, load_index, errors):
    """Preserve the exchange observation; a delayed index bar can never pass the live gate."""
    if primary.get("status") == "PASS":
        return primary
    checked = clock()
    try:
        row = load_index(checked.date().isoformat())
        checked = clock()
        if row.get("source") != "Yahoo Finance ^TWII" or not taiex_usable(row, checked):
            errors.append({"provider": "Yahoo Finance ^TWII", "error_type": "INVALID_SESSION_QUOTE"})
            return primary
        stamp = taipei(row["trade_time"])
        if primary.get("trade_time") and primary.get("price"):
            try:
                primary_stamp = taipei(primary["trade_time"])
            except (ValueError, TypeError):
                primary_stamp = None
            if primary_stamp and stamp <= primary_stamp <= checked:
                return primary
        return {**row, "is_live": False, "status": "DELAYED_REFERENCE",
                "freshness": quote_status(row["price"], stamp, checked),
                "age_seconds": round((checked - stamp).total_seconds(), 1),
                "data_kind": "bar", "formal_sample_eligible": False, "mis_observation": primary}
    except Exception as exc:
        errors.append({"provider": "Yahoo Finance ^TWII", "error_type": type(exc).__name__})
        return primary


def collect(clock, load_tw=mis, load_yahoo=observe, load_topix=actual_topix, load_index=yahoo_taiex):
    started = clock()
    try:
        tw = load_tw()
        errors = []
    except Exception as exc:
        tw = {}
        errors = [{"provider": "TWSE_MIS", "error_type": type(exc).__name__}]
        if isinstance(getattr(exc, "code", None), int):
            errors[0]["http_status"] = exc.code
    markets = {"tw": {name: tw.get(name, {"status": "MISSING"})
                      for name in ("TAIEX", "TPEX")}}
    markets["tw"]["TAIEX"] = index_preview(markets["tw"]["TAIEX"], clock, load_index, errors)
    for region, symbols in SYMBOLS.items():
        markets[region] = {name: regional(ticker, clock, load_yahoo)
                           for name, ticker in symbols.items()}
    yahoo_topix = markets["jp"]["TOPIX"]
    if yahoo_topix["status"] != "PASS":
        markets["jp"]["TOPIX"] = {**load_topix(clock()), "yahoo_observation": yahoo_topix}
    return {"schema_version": "asia-intraday-v1", "collected_at_taipei": started.isoformat(),
            "completed_at_taipei": clock().isoformat(), "markets": markets, "errors": errors,
            "status": "PASS" if all(row["status"] == "PASS" for group in markets.values()
                                   for row in group.values()) else "PARTIAL"}


def main():
    clock = lambda: datetime.now(TW)
    started = clock()
    if not scheduled_window(started):
        print("SKIP: outside XTAI collection window")
        return
    # Keep only run-specific archival observations, with no shared report or latest path.
    path = write_snapshot(collect(clock), started.date().isoformat(), "asia-intraday")
    path.unlink()


if __name__ == "__main__":
    main()
