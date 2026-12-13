"""Read-only public report diagnostics. Example: python provider_health.py 2026-12-11."""
import argparse
import json
import math
import subprocess
from collections import Counter, defaultdict
from datetime import date, datetime

from report_contract import ASIA_REQUIRED, US_REQUIRED
from report_handoff import git
from session_calendar import calendar


def elapsed(start, end):
    try:
        seconds = (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
        return round(seconds, 2) if seconds >= 0 else None
    except (TypeError, ValueError):
        return None


def observations(data, slot):
    sections = data.get("readiness", {}).get("sections", {})
    cross = data.get("cross_market", {})
    morning = slot == "morning"
    codes = {"us": US_REQUIRED, **(ASIA_REQUIRED if morning else {})}
    for region, symbols in codes.items():
        for symbol in symbols:
            if region == "us":
                group = "us_regular_close" if morning else "us_intraday"
                source = data.get(group, {}) if morning else cross.get(region, {})
                key = symbol
            else:
                group, key = "asia_open", region + "/" + symbol
                source = cross.get(region, {})
            status = sections.get(group, {}).get("items", {}).get(key, "UNKNOWN")
            yield key, source.get(symbol) or {}, status
    tx = data.get("futures", {}).get("TXFR1") or {}
    group = "tx_completed_night" if morning else "tx_live"
    yield "TXFR1", tx, sections.get(group, {}).get("items", {}).get("TXFR1", "UNKNOWN")
    if morning:
        settlement = tx.get("settlement_reference") or {}
        yield "TX_SETTLEMENT", settlement, settlement.get("status", "UNKNOWN")
    identity = data.get("security_identity") or {}
    yield "SPCX_IDENTITY", identity, identity.get("status", "UNKNOWN")


def summarize(rows):
    statuses = Counter(item["status"] for item in rows)
    ages = sorted(item["age_seconds"] for item in rows if item["age_seconds"] is not None)
    fallback = [item["fallback"] for item in rows if item["fallback"] is not None]
    n = len(rows) - statuses["MARKET_CLOSED"] - statuses["UNKNOWN"]
    passed = statuses["PASS"] + statuses["VERIFIED_CURRENT_SECURITY"]
    return dict(statuses=dict(statuses), evaluated=n, pass_rate=passed/n if n else None,
                age_n=len(ages), age_p95_seconds=ages[math.ceil(.95*len(ages))-1] if ages else None,
                fallback_n=len(fallback), fallback_rate=sum(fallback)/len(fallback) if fallback else None)


def review(ref, end, count=20):
    ref = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    cal = calendar("XTAI")
    last = cal.date_to_session(end, direction="previous")
    groups = defaultdict(list)
    gaps = {}
    for offset in range(1-count, 1):
        day = cal.session_offset(last, offset).date().isoformat()
        for slot in ("morning", "evening"):
            path = f"reports/{day}/{slot}.json"
            try:
                data = json.loads(git("show", ref + ":" + path))
                generated = data["generated_at_taipei"]
                if (data["scenario"] != slot or data["execution_kind"] != "REPORT"
                        or not generated.startswith(day + "T")):
                    raise ValueError
                batch = {}
                for symbol, item, status in observations(data, slot):
                    selection = item.get("regional_selection") or {}
                    source = selection.get("selected_source") or item.get("source")
                    primary = selection.get("primary_source")
                    stamp = item.get("trade_time") or item.get("latest_bar_at_taipei") or item.get("cash_session_closed_at")
                    batch[slot + "/" + symbol] = dict(
                        date=day, status=status or "UNKNOWN", source=source,
                        observed_at=stamp, generated_at=generated, source_date=item.get("source_date"),
                        age_seconds=elapsed(stamp, generated), http_status=item.get("http_status"),
                        fallback=source != primary if source and primary else None)
            except (subprocess.CalledProcessError, ValueError, TypeError, KeyError, AttributeError) as exc:
                gaps[path] = type(exc).__name__
                continue
            for key, row in batch.items():
                groups[key].append(row)
    return dict(revision=ref, sessions=count, missing_or_invalid=gaps,
                summary={k: summarize(v) for k, v in groups.items()}, evidence=groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("end", type=date.fromisoformat)
    parser.add_argument("--ref", default="origin/data/snapshots")
    args = parser.parse_args()
    print(json.dumps(review(args.ref, args.end), indent=2, ensure_ascii=False))
