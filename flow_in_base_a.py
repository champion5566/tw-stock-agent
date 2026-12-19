"""Compare Flow-in signals with matched controls using archived public daily data."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
import json
from pathlib import Path
from statistics import median
import subprocess

from daytrade_flow_in import ASSUMPTIONS, by_session, numeric, screen_stock
from session_calendar import calendar

COST = Decimal("0.00521")
GAP_REASONS = {
    "MISSING_T_CLOSE": "缺 T 日收盤結果",
    "COLLECTED_AT_OR_AFTER_OPEN": "採集不早於 T 日開盤",
    "CONFLICTING_T_OHLC": "來源間 T 日 OHLC 矛盾",
    "INVALID_T_OHLC": "T 日 OHLC 無效",
    "OTHER_OUTCOME_GAP": "其他（如前收缺漏或開盤前發布證據不足）",
}


def evidence_time(stamp):
    try:
        recorded = datetime.fromisoformat(stamp)
        return recorded if recorded.tzinfo is not None else None
    except (TypeError, ValueError):
        return None


def available(stamp, cutoff):
    recorded = evidence_time(stamp)
    return recorded is not None and recorded < cutoff


def valid_bar(row):
    opening, high, low, close = (numeric(row.get(field), positive=True)
                                 for field in ("open", "max", "min", "close"))
    if None in (opening, high, low, close) or not low <= min(opening, close) <= max(opening, close) <= high:
        return None
    return opening, high, low, close


def outcome(row, prior):
    bar = valid_bar(row)
    previous = numeric(prior.get("close"), positive=True)
    if not bar or previous is None:
        return "INVALID_OHLC_OR_PREVIOUS_CLOSE", None
    opening, high, low, close = bar
    if opening == high == low:
        return "ONE_PRICE_SESSION", None
    return "VALID", {"mfe": (high - opening) / opening, "mae": (low - opening) / opening,
                     "open_to_close_net": (close - opening) / opening - COST,
                     "gap_gt_4pct": (opening - previous) / previous > Decimal("0.04")}


def dated_outcome(row, prior, trade_date, symbol):
    if row.get("date") != trade_date or row.get("stock_id") != symbol or row.get("close") is None:
        return "MISSING_T_CLOSE", None
    status, metrics = outcome(row, prior)
    if status != "INVALID_OHLC_OR_PREVIOUS_CLOSE":
        return status, metrics
    # Test T OHLC independently; the actual calculation still requires T−1 close.
    return ("OTHER_OUTCOME_GAP" if valid_bar(row) else "INVALID_T_OHLC"), None


def summarize(rows):
    if not rows:
        return {"n": 0, "status": "INSUFFICIENT_SAMPLE"}
    return {
        "n": len(rows),
        **{f"median_{key}_pct": round(float(100 * median(row[key] for row in rows)), 3)
           for key in ("mfe", "mae", "open_to_close_net")},
        "mfe_ge_1_5pct_rate": round(100 * sum(row["mfe"] >= Decimal("0.015") for row in rows) / len(rows), 1),
        "gap_gt_4pct_rate": round(100 * sum(row["gap_gt_4pct"] for row in rows) / len(rows), 1),
    }


def assess_day(trade_date, morning, publication, evening, identity, *, signal_audit=None):
    cal = calendar("XTAI")
    cutoff = cal.session_open(trade_date).to_pydatetime()
    t_minus_one = cal.previous_session(trade_date).date()
    count = max(ASSUMPTIONS["volume_average_windows"]) + ASSUMPTIONS["flow_lookback_sessions"]
    days = [stamp.date().isoformat() for stamp in cal.sessions_in_range(
        t_minus_one - timedelta(days=90), t_minus_one)[-count:]]
    groups, audits = defaultdict(list), []
    counts = Counter()
    stocks = ordinary_stocks(morning)
    received = evidence_time(morning.get("collection_completed_at_taipei"))
    published = evidence_time(publication)
    if (morning.get("trade_date_requested", trade_date) != trade_date
            or morning.get("slot", "morning") != "morning"
            or not (received and published and received <= published < cutoff)):
        counts["SIGNAL_NOT_VERIFIED_BEFORE_OPEN"] += 1
        if stocks:
            # A missing or malformed clock differs from a proven late collection.
            key = "COLLECTED_AT_OR_AFTER_OPEN" if received and received >= cutoff else "OTHER_OUTCOME_GAP"
            counts[key] += len(stocks)
        return [], dict(counts)
    for symbol, stock in sorted(stocks.items()):
        prices = by_session(stock.get("daily_ohlcv", {}).get("history", []), symbol, days)
        flows = by_session(stock.get("institutional", {}).get("history", []), symbol, days)
        checks = screen_stock(days, prices, flows)["checks"]
        target = evening.get("stocks", {}).get(symbol, {}).get("daily_ohlcv", {})
        row = target.get("data") or {}
        quality, metrics = dated_outcome(row, prices.get(days[-1], {}), trade_date, symbol)
        if not row:
            quality = evening.get("evidence", {}).get(symbol, {}).get("status", quality)
        if signal_audit is not None:
            signal_audit[symbol] = {"signal_session": days[-1], "checks": checks,
                                    "previous_close": prices.get(days[-1], {}).get("close"),
                                    "outcome_status": quality}
        counts[quality] += 1
        record = identity.get(symbol, {})
        if record.get("snapshot_status") == "PREVIEW_ONLY":
            record = {}
        industry = record.get("industry") if (record.get("source")
                   and available(record.get("observed_at"), cutoff)) else None
        restricted = record.get("restriction")
        if (not record.get("restriction_source") or record.get("restriction_date") != trade_date
                or not available(record.get("restriction_observed_at"), cutoff)):
            restricted = None
        if not industry:
            counts["INDUSTRY_DATA_GAP"] += 1
        if restricted not in ("CLEAR", "RESTRICTED"):
            counts["RESTRICTION_DATA_GAP"] += 1
        if not industry or restricted == "RESTRICTED" or checks["liquidity"] is not True:
            continue
        if None in checks.values():
            counts["SIGNAL_INPUT_DATA_GAP"] += 1
            continue
        cohort = "verified" if restricted == "CLEAR" else "restriction_data_gap"
        groups[industry, cohort].append((all(checks.values()), metrics))
    for (industry, cohort), rows in sorted(groups.items()):
        selected = [row for candidate, row in rows if candidate]
        controls = [row for candidate, row in rows if not candidate]
        if len(selected) >= ASSUMPTIONS["min_industry_members"] and controls:
            audits.append({"trade_date": trade_date, "signal_session": days[-1], "industry": industry,
                           "cohort": cohort, "candidate_count_before_outcome": len(selected),
                           "control_count_before_outcome": len(controls),
                           "candidates": summarize([row for row in selected if row is not None]),
                           "controls": summarize([row for row in controls if row is not None])})
        else:
            counts["NO_MATCHED_GROUP"] += 1
    return audits, dict(counts)


def git(*args):
    return subprocess.check_output(["git", *args], text=True, stderr=subprocess.DEVNULL).strip()


def archive(revision, path):
    try:
        history = git("log", "--first-parent", "--diff-filter=A", "--format=%H %cI", revision, "--", path)
        commit, publication = history.splitlines()[-1].split(" ", 1)
        return json.loads(git("show", f"{commit}:{path}")), publication
    except (subprocess.CalledProcessError, ValueError, IndexError):
        return {}, None


def ordinary_stocks(bundle):
    return {key: value for key, value in bundle.get("stocks", {}).items()
            if len(key) == 4 and key.isascii() and key.isdecimal() and not key.startswith("0")}


def resolve_outcomes(revision, day, symbols):
    """Resolve whole T bars only. Never return history or flows to the signal screen."""
    cal = calendar("XTAI")
    close = cal.session_close(day).to_pydatetime()
    following = cal.next_session(day).date().isoformat()
    candidates = defaultdict(list)
    invalid, references = set(), {}
    for kind, path in (("RAW", f"{day}/evening.json"),
                       ("REPORT", f"reports/{day}/evening.json"),
                       ("NEXT_SESSION", f"{following}/morning.json")):
        bundle, stamp = archive(revision, path)
        if kind == "REPORT":
            if (bundle.get("execution_kind") != "REPORT" or bundle.get("scenario") != "evening"
                    or bundle.get("target_session_date") != day):
                continue
            fetched = (bundle.get("source_fetched_at") or {}).get("market")
        else:
            expected = (following, "morning") if kind == "NEXT_SESSION" else (day, "evening")
            if (bundle.get("trade_date_requested"), bundle.get("slot")) != expected:
                continue
            fetched = bundle.get("fetched_at_taipei")
        observed, published = evidence_time(fetched), evidence_time(stamp)
        if not (observed and published and close <= observed <= published):
            continue
        for symbol in symbols:
            stock = (bundle.get("stocks") or {}).get(symbol) or {}
            daily = stock.get("daily_ohlcv") or {}
            expected_status = "PRIOR_SESSION" if kind == "NEXT_SESSION" else "PASS"
            if (daily.get("source_date") != day
                    or daily.get("data_kind") != "daily" or daily.get("is_live") is not False
                    or (kind == "REPORT" and (daily.get("target_session") != day
                                              or daily.get("provider_status") != "PASS"))):
                continue
            row = daily.get("data") or {}
            if not isinstance(row, dict) or row.get("stock_id") != symbol or row.get("date") != day:
                continue
            reference_only = kind == "NEXT_SESSION" and daily.get("status") == "STALE"
            if daily.get("status") != expected_status and not reference_only:
                continue
            values = valid_bar(row)
            if not values:
                invalid.add(symbol)
                continue
            bar = {key: row[key] for key in ("open", "max", "min", "close")}
            item = {"source": kind, "path": path, "observed_at": fetched, "published_at": stamp,
                    "ohlc": bar, "source_status": daily["status"],
                    "status": "ONE_PRICE_SESSION" if len(set(values)) == 1 else "VALID"}
            if reference_only:
                references[symbol] = {**item, "status": "REFERENCE_ONLY"}
            else:
                candidates[symbol].append(item)

    stocks, evidence = {}, {}
    for symbol in sorted(symbols):
        choices = candidates[symbol]
        if not choices:
            evidence[symbol] = {"status": "INVALID_T_OHLC" if symbol in invalid else "MISSING_T_CLOSE"}
            if symbol in references:
                evidence[symbol]["reference"] = references[symbol]
            continue
        if len({valid_bar(item["ohlc"]) for item in choices}) > 1:
            evidence[symbol] = {"status": "CONFLICTING_T_OHLC", "sources": choices}
            continue
        evidence[symbol] = choices[0]
        row = {"date": day, "stock_id": symbol, **choices[0]["ohlc"]}
        stocks[symbol] = {"daily_ohlcv": {"data": row}}
    return {"stocks": stocks, "evidence": evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-ref", required=True)
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--end", required=True, type=date.fromisoformat)
    parser.add_argument("--identity", type=Path, help="Dated industry and restriction evidence JSON keyed by trade date and symbol")
    parser.add_argument("--gap-table", action="store_true", help="Print the outcome exclusions as a Markdown table")
    args = parser.parse_args()
    revision = git("rev-parse", "--verify", "--end-of-options", args.data_ref + "^{commit}")
    identity = json.loads(args.identity.read_text()) if args.identity else {}
    counts = Counter()
    groups, history = [], {}
    for stamp in calendar("XTAI").sessions_in_range(args.start, args.end):
        day = stamp.date().isoformat()
        morning, publication = archive(revision, f"{day}/morning.json")
        evening = resolve_outcomes(revision, day, ordinary_stocks(morning))
        signals = {}
        groups_for_day, audit = assess_day(day, morning, publication, evening, identity.get(day, {}),
                                           signal_audit=signals)
        history[day] = {"morning_published_at": publication,
                        "morning_collected_at": morning.get("collection_completed_at_taipei"),
                        "preopen_verified": not audit.get("SIGNAL_NOT_VERIFIED_BEFORE_OPEN"),
                        "counts": audit, "signals": signals, "outcomes": evening["evidence"]}
        groups.extend(groups_for_day)
        counts.update(audit)
    gaps = {key: counts[key] for key in GAP_REASONS}
    if args.gap_table:
        print("| 排除原因 | 筆數 |\n|---|---:|")
        for key, label in GAP_REASONS.items():
            print(f"| {label} | {gaps[key]} |")
        print(f"| 一價盤（另列） | {counts['ONE_PRICE_SESSION']} |")
        return
    print(json.dumps({"data_revision": revision, "start": args.start.isoformat(),
                      "end": args.end.isoformat(), "status": "UNVERIFIED",
                      "cost_bps_assumption": 52.1, "thresholds": "ASSUMPTION",
                      "limitation": "Daily OHLC cannot verify VWAP/ORB or order of intraday extremes.",
                      "counts": counts, "outcome_gap_breakdown": gaps, "matched_groups": groups,
                      "daily_evidence": history}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
