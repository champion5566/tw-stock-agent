"""Capture public Base A identity evidence for the current Taipei date."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
import json
from pathlib import Path
import re

from daytrade_flow_in import STOCK_INFO, industry_for
from market_sources import FINMIND_URL, finmind
from quote_quality import TW
from regional_quotes import get
from session_calendar import calendar

DEFAULT_UNIVERSE = Path(__file__).parent / "config/flow-in-base-a-universe.json"
SOURCES = {
    "TWSE_DISPOSITION": "https://openapi.twse.com.tw/v1/announcement/punish",
    "TWSE_ALTERED_TRADING": "https://openapi.twse.com.tw/v1/exchangeReport/TWT85U",
    "TPEX_DISPOSITION": "https://www.tpex.org.tw/openapi/v1/tpex_disposal_information",
    "TPEX_ALTERED_TRADING": "https://www.tpex.org.tw/openapi/v1/tpex_cmode",
}
INDUSTRY_SOURCE = FINMIND_URL + "?dataset=" + STOCK_INFO


def roc_day(text):
    match = re.fullmatch(r"(\d{3})/?(\d{2})/?(\d{2})", str(text).strip())
    if not match:
        return None
    year, month, day = map(int, match.groups())
    try:
        return date(year + 1911, month, day)
    except ValueError:
        return None


def active_disposition(row, day):
    raw = row.get("DispositionPeriod")
    bounds = [roc_day(value) for value in re.split(r"[~～]", raw)] if isinstance(raw, str) else []
    announcement = roc_day(row.get("Date"))
    return (len(bounds) == 2 and all(bounds) and announcement is not None
            and announcement <= day and bounds[0] <= day <= bounds[1])


def relevant_restrictions(feeds, symbol, day):
    evidence = {}
    for name, feed in feeds.items():
        code_field = "Code" if name.startswith("TWSE") else "SecuritiesCompanyCode"
        rows = [row for row in feed["rows"] if str(row.get(code_field, "")).strip() == symbol]
        if name.endswith("_DISPOSITION"):
            restricted = any(active_disposition(row, day) for row in rows)
        elif name == "TPEX_ALTERED_TRADING":
            restricted = any(roc_day(row.get("Date")) == day and str(row.get("AlteredTrading", "")).strip()
                             in {"Y", "Ｙ"} for row in rows)
        else:
            # TWT85U does not carry an effective date for its list.
            restricted = False
        evidence[name] = {
            "source": SOURCES[name], "observed_at": feed["observed_at"],
            "status": "RESTRICTED" if restricted else feed["status"],
            "matching_rows": len(rows),
        }
    return evidence


def get_rows(url):
    return get(url).json()


def read_feed(load, clock):
    try:
        rows = load()
        if not isinstance(rows, list) or any(not isinstance(item, dict) for item in rows):
            raise ValueError("Invalid public source payload")
        status = "FETCHED"
    except (OSError, ValueError) as exc:
        rows, status = [], type(exc).__name__
    return {"rows": rows, "status": status, "observed_at": clock().isoformat()}


def capture(symbols, *, clock, load_official=get_rows, load_finmind=finmind, preview=False):
    started = clock()
    day = started.date()
    cal = calendar("XTAI")
    cutoff = cal.session_open(day.isoformat()).to_pydatetime() if cal.is_session(day.isoformat()) else None
    if not preview and (cutoff is None or started >= cutoff):
        raise ValueError("Capture must start on a trading day before market open; use --preview to probe")
    with ThreadPoolExecutor(max_workers=5) as pool:
        industry_task = pool.submit(read_feed, lambda: load_finmind(STOCK_INFO, "", "", ""), clock)
        official_tasks = {name: pool.submit(read_feed, lambda u=url: load_official(u), clock)
                          for name, url in SOURCES.items()}
        industries = industry_task.result()
        feeds = {name: task.result() for name, task in official_tasks.items()}
    completed = clock()
    if not preview and (completed.date() != day or completed >= cutoff):
        raise ValueError("Capture did not complete before market open")
    results = {}
    for symbol in sorted(set(symbols)):
        industry = industry_for(industries["rows"], symbol, day.isoformat())
        restrictions = relevant_restrictions(feeds, symbol, day)
        active = [item["source"] for item in restrictions.values() if item["status"] == "RESTRICTED"]
        results[symbol] = {
            "industry": industry["name"] if industry else None,
            "source": INDUSTRY_SOURCE if industry else None,
            "observed_at": industries["observed_at"],
            "industry_source_date": industry["source_date"] if industry else None,
            "industry_status": "OBSERVED" if industry else "DATA_GAP",
            "restriction": "RESTRICTED" if active else "DATA_GAP",
            "restriction_date": day.isoformat(),
            "restriction_source": ", ".join(active) if active else ", ".join(SOURCES.values()),
            "restriction_observed_at": completed.isoformat(),
            "restriction_evidence": restrictions,
            "snapshot_status": "PREVIEW_ONLY" if preview else "PREOPEN_CAPTURED",
        }
    return {day.isoformat(): results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--universe", type=Path, default=DEFAULT_UNIVERSE)
    parser.add_argument("--preview", action="store_true", help="Probe now, mark output ineligible for Base A")
    args = parser.parse_args()
    try:
        groups = json.loads(args.universe.read_text(encoding="utf-8"))
        symbols = [symbol for group in groups.values() for symbol in group]
        if not symbols or any(not re.fullmatch(r"[1-9][0-9]{3}", symbol) for symbol in symbols):
            raise ValueError("Expected public four-digit ordinary stock codes")
        result = capture(symbols, clock=lambda: datetime.now(TW), preview=args.preview)
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
