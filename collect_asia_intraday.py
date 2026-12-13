"""Read-only scheduled Asian market observations, outside report publishing."""
from datetime import datetime, time

from collect_cross_market import ASSETS, observe
from collect_intraday import mis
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


def collect(clock, load_tw=mis, load_yahoo=observe, load_topix=actual_topix):
    started = clock()
    try:
        tw = load_tw()
        errors = []
    except Exception as exc:
        tw = {}
        errors = [{"provider": "TWSE_MIS", "error_type": type(exc).__name__}]
    markets = {"tw": {name: tw.get(name, {"status": "MISSING"})
                      for name in ("TAIEX", "TPEX")}}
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
