"""PRIVATE prospective paper experiment. Never use in CI/public output or formal ACT.

Freeze before cutoff, persist exact bytes outside GitHub, verify independent creation
receipt, then settle after the third following session closes. Not the historical H3
strategy: one preregistered position, prior-close limit, conservative auction proxy.
"""
import argparse
from datetime import datetime, time
import hashlib
import json
import os
import re
from statistics import mean
import sys

from external_radar import radar, MIN_TURNOVER, asset_url
from paper_actions import evaluate, opening, positive, TW
from session_calendar import calendar, completed_session, session_close
from tw_market_friction import cost_assumptions

VERSION = "private-vol-break-limit-h3-v1"
CODE = re.compile(r"[1-9][0-9]{3}")
HOLD_SESSIONS = 3


def stamp(value):
    moment = datetime.fromisoformat(value)
    if moment.utcoffset() is None:
        raise ValueError("timezone required")
    return moment


def window(target):
    cal = calendar("XTAI")
    entry = cal.next_session(target).date().isoformat()
    exit_day = entry
    for _ in range(HOLD_SESSIONS):
        exit_day = cal.next_session(exit_day).date().isoformat()
    cutoff = datetime.combine(datetime.fromisoformat(entry).date(), time(8, 38), TW)
    return entry, exit_day, cutoff


def costs(kind):
    rates = cost_assumptions(kind)
    return {"version": VERSION, "trade_method": "cash_swing", "instrument_type": kind,
            "fee_bps_per_side": rates["commission_each_side"] * 10000,
            "sell_tax_bps": rates["sell_tax_rate"] * 10000,
            "slippage_bps_per_side": rates["slippage_each_side"] * 10000}


def action_for(record, code, limit):
    return {"id": VERSION + ":" + record["entry_day"], "version": VERSION,
            "symbol": code, "entry_day": record["entry_day"], "exit_day": record["exit_day"],
            "earliest_at": datetime.combine(datetime.fromisoformat(record["entry_day"]).date(),
                                            time(9), TW).isoformat(),
            "rule": "PREPLACED_BUY_LIMIT_OPEN_TO_OPEN", "limit": limit,
            "invalidation": "CANCEL_IF_ENTRY_AUCTION_MISSED", "benchmark": "0050",
            "costs": costs("stock")}


def freeze(now, clock, daily, read_radar=radar):
    target = completed_session("XTAI", now)["date"]
    entry, exit_day, cutoff = window(target)
    d = {"mode": "PRIVATE_PAPER_RESEARCH", "version": VERSION, "formal_sample_eligible": False,
         "target_session_date": target, "entry_day": entry, "exit_day": exit_day,
         "cutoff_taipei": cutoff.isoformat(), "requested_at": now.isoformat(),
         "status": "AFTER_CUTOFF", "candidate_checks": [], "action": None,
         "source": None, "frozen_at": now.isoformat()}
    # Only today's actual pre-open window; never retrospectively freeze.
    if now.astimezone(TW).date().isoformat() != entry or now >= cutoff:
        return d
    r = read_radar(target, session_close("XTAI", target), cutoff, now, clock)
    d["source"] = {k: r.get(k) for k in ("source_url", "target_session_date", "status",
                                         "published_at", "fetched_at_taipei")}
    d["status"] = "RADAR_UNAVAILABLE"
    codes = r.get("candidate_codes")
    if (r.get("status") == "RESEARCH_ONLY" and r.get("retrospective") is False
            and r.get("target_session_date") == target and isinstance(codes, list)
            and len(codes) <= 3 and all(isinstance(c, str) and CODE.fullmatch(c) for c in codes)
            and len(set(codes)) == len(codes)):
        d["status"] = "NO_ELIGIBLE"
        d["candidate_order"] = codes
        for code in codes:
            # Use existing strict completed-session history adapter. No flow/margin
            # required for a volume hypothesis; no new provider or extra rank score.
            item, proof = daily(code, "daily_ohlcv", 20, target, clock)
            rows = item.get("history") or []
            check = {"symbol": code, "status": "INDEPENDENT_DATA_GAP",
                     "evidence": {k: proof.get(k) for k in
                                  ("source_url", "dataset", "source_date", "status",
                                   "requested_at_taipei", "received_at_taipei", "qualified_rows")}}
            d["candidate_checks"].append(check)
            try:
                received = stamp(proof["received_at_taipei"])
                recent = rows[-20:]
                amounts = [row.get("Trading_money") for row in recent]
                current = recent[-1]
                close = current.get("close")
                bar = {"open": current.get("open"), "high": current.get("max"),
                       "low": current.get("min"), "volume": current.get("Trading_Volume"),
                       "ref": proof.get("source_url")}
                if (proof["status"] != "QUALIFIED" or proof["source_date"] != target
                        or proof["dataset"] != "TaiwanStockPrice"
                        or len(recent) != 20 or current.get("date") != target
                        or current.get("stock_id") != code or not positive(close)
                        or opening(bar) is None or not bar["low"] <= close <= bar["high"]
                        or not all(positive(x) for x in amounts) or not now <= received <= cutoff):
                    raise ValueError
            except (IndexError, KeyError, TypeError, ValueError):
                d["status"] = "INDEPENDENT_DATA_GAP"
                break  # no substitution for an unverified higher-priority symbol
            check["independent_average_turnover_twd"] = mean(amounts)
            if mean(amounts) < MIN_TURNOVER:
                check["status"] = "BELOW_LIQUIDITY"
                continue
            check.update(status="ELIGIBLE", independent_prior_close=close)
            d.update(status="FROZEN", action=action_for(d, code, close))
            break  # fixed first qualified; no lower-priority trade
    frozen = clock()
    d["frozen_at"] = frozen.isoformat()
    if not now <= frozen < cutoff:
        d.update(status="AFTER_CUTOFF", action=None, candidate_checks=[])
        d.pop("candidate_order", None)
    return d


def digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def verify(record, receipt, now):
    """Receipt must be externally read from immutable private-store metadata.

    A caller-provided time alone does not certify publication; the operator must
    independently read back exact saved bytes plus first creation timestamp.
    """
    if (record["mode"] != "PRIVATE_PAPER_RESEARCH" or record["version"] != VERSION
            or record["formal_sample_eligible"] is not False or receipt["sha256"] != digest(record)):
        raise ValueError("record or readback hash mismatch")
    entry, exit_day, cutoff = window(record["target_session_date"])
    if (record["entry_day"], record["exit_day"], stamp(record["cutoff_taipei"])) != (entry, exit_day, cutoff):
        raise ValueError("wrong session window")
    created = stamp(receipt["created_at"])
    started, frozen = stamp(record["requested_at"]), stamp(record["frozen_at"])
    if (started.astimezone(TW).date().isoformat() != entry
            or not started <= frozen <= created < cutoff or created > now):
        raise ValueError("no timely private-store receipt")
    if record["status"] not in ("FROZEN", "NO_ELIGIBLE", "RADAR_UNAVAILABLE", "INDEPENDENT_DATA_GAP"):
        raise ValueError("not a prospective freeze")
    source = record["source"]
    if source["target_session_date"] != record["target_session_date"] or source["source_url"] != asset_url(record["target_session_date"]):
        raise ValueError("wrong radar source")
    if record["status"] != "RADAR_UNAVAILABLE":
        if (source["status"] != "RESEARCH_ONLY" or not session_close("XTAI", record["target_session_date"])
                <= stamp(source["published_at"]) <= stamp(source["fetched_at_taipei"]) <= frozen):
            raise ValueError("not timely live source")
    action = record["action"]
    checks = record["candidate_checks"]
    if (len(checks) > 3 or any(not CODE.fullmatch(c["symbol"]) for c in checks)
            or len({c["symbol"] for c in checks}) != len(checks)):
        raise ValueError("invalid candidate scope")
    if record["status"] != "RADAR_UNAVAILABLE":
        order = record["candidate_order"]
        if (len(order) > 3 or len(set(order)) != len(order) or any(not CODE.fullmatch(c) for c in order)
                or [c["symbol"] for c in checks] != order[:len(checks)]):
            raise ValueError("candidate order changed")
        if record["status"] == "NO_ELIGIBLE" and (len(checks) != len(order) or any(c["status"] != "BELOW_LIQUIDITY" for c in checks)):
            raise ValueError("no eligible candidates not established")
    if record["status"] == "FROZEN":
        selected = checks[-1]
        evidence = selected["evidence"]
        if (any(c["status"] != "BELOW_LIQUIDITY" for c in checks[:-1])
                or selected["status"] != "ELIGIBLE" or evidence["status"] != "QUALIFIED"
                or evidence["source_date"] != record["target_session_date"]
                or evidence["dataset"] != "TaiwanStockPrice" or evidence["qualified_rows"] < 20
                or selected["independent_average_turnover_twd"] < MIN_TURNOVER
                or not started <= stamp(evidence["received_at_taipei"]) <= frozen
                or not positive(selected["independent_prior_close"])
                or action != action_for(record, selected["symbol"], selected["independent_prior_close"])):
            raise ValueError("action rule or independent proof differs")
    elif action is not None:
        raise ValueError("unexpected action")
    return created


def quote_reader(symbols, entry, exit_day, reader):
    """One exact-date-range FinMind query per symbol; no stale or duplicate rows."""
    from market_sources import FINMIND_URL
    indexed = {}
    for code in symbols:
        try:
            rows = reader("TaiwanStockPrice", code, entry, exit_day)
        except Exception:
            continue  # never echo provider URL/token errors or retry
        for day in (entry, exit_day):
            items = [row for row in rows if isinstance(row, dict)
                     and row.get("date") == day and row.get("stock_id") == code]
            if len(items) != 1:
                continue
            row = items[0]
            bar = {"open": row.get("open"), "high": row.get("max"), "low": row.get("min"),
                   "volume": row.get("Trading_Volume"), "ref": f"{FINMIND_URL}|TaiwanStockPrice|{code}|{day}"}
            if opening(bar) is not None:
                indexed[code, day] = bar
    return lambda code, day: indexed.get((code, day))


def benchmark_return(buy, sell):
    rate = cost_assumptions("etf")
    fee = rate["commission_each_side"]
    slip = rate["slippage_each_side"]
    return sell * (1-slip) * (1-fee-rate["sell_tax_rate"]) / (buy * (1+slip) * (1+fee)) - 1


def settle(record, receipt, now, reader):
    created = verify(record, receipt, now)
    entry, exit_day = record["entry_day"], record["exit_day"]
    d = {"version": VERSION, "formal_sample_eligible": False, "entry_day": entry,
         "exit_day": exit_day, "freeze_sha256": digest(record), "status": record["status"],
         "net_return": None, "benchmark_net_return": None, "cash_return": 0.0}
    if now < session_close("XTAI", exit_day):
        return {**d, "status": "PENDING_WINDOW"}
    if record["status"] in ("RADAR_UNAVAILABLE", "INDEPENDENT_DATA_GAP"):
        return d  # missing evidence is NOT a zero return or qualifying cash result
    action = record["action"]
    quote = quote_reader(["0050"] + ([action["symbol"]] if action else []), entry, exit_day, reader)
    buy_bar, sell_bar = quote("0050", entry), quote("0050", exit_day)
    buy, sell = opening(buy_bar), opening(sell_bar)
    if None in (buy, sell):
        return {**d, "status": "NO_BENCHMARK_EVIDENCE"}
    d.update(benchmark_net_return=benchmark_return(buy, sell),
             benchmark_refs=[buy_bar["ref"], sell_bar["ref"]])
    if not action:
        return {**d, "status": "NO_ELIGIBLE_CASH", "net_return": 0.0}
    result = evaluate(action, created, quote, exit_day, private_symbol=action["symbol"])
    d.update(status=result["status"], simulation=result)
    if result["status"] == "SIMULATED":
        d["net_return"] = result["net_return"]
    elif result["status"] == "NOT_TRIGGERED":
        d.update(status="NOT_TRIGGERED_CASH", net_return=0.0)
    return d


def summarize_private(rows):
    # One predetermined cohort per planned non-overlapping window; exclude later
    # overlaps even if the earlier trade did not execute or lacked evidence.
    settled, end, seen = [], "", set()
    included, excluded = [], []
    for row in sorted(rows, key=lambda r: r["entry_day"]):
        if row["entry_day"] in seen:
            raise ValueError("duplicate entry cohort")
        seen.add(row["entry_day"])
        if row["entry_day"] <= end:
            excluded.append(row["entry_day"])
            continue
        end = row["exit_day"]
        included.append(row)
        if row["net_return"] is not None and row["benchmark_net_return"] is not None:
            settled.append(row)
    equity = benchmark = 1.0
    for row in settled:
        equity *= 1 + row["net_return"]
        benchmark *= 1 + row["benchmark_net_return"]
    executions = sum(r["status"] == "SIMULATED" for r in settled)
    return {"distinct_settled_windows": len(settled), "simulated_executions": executions,
            "cash_windows": len(settled)-executions, "unsettled_or_missing": len(included)-len(settled),
            "overlapping_excluded": excluded,
            "net_return": equity-1 if settled else None,
            "benchmark_net_return": benchmark-1 if settled else None,
            "cash_return": 0.0 if settled else None,
            "stage": ("COLLECT_LT20" if executions < 20 else "DIAGNOSTIC_ONLY"
                      if executions < 60 else "REVIEW_GATE_NOT_PROOF")}


def main():
    # Prevent accidental public CI logs/artifacts; no filesystem writes here.
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("Private paper CLI disabled in automated CI")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--settle", action="store_true", help="Read new private receipt/record envelopes from stdin")
    mode.add_argument("--summarize", action="store_true", help="Summarize saved private settlement rows, no provider calls")
    args = parser.parse_args()
    now = datetime.now(TW)
    if args.freeze:
        from adhoc_briefing import candidate_fetch_section
        result = freeze(now, lambda: datetime.now(TW), candidate_fetch_section)
        out = {"record": result, "sha256": digest(result)}
    elif args.summarize:
        rows = json.load(sys.stdin)
        if not isinstance(rows, list) or len(rows) > 500:
            raise SystemExit("Expected at most 500 verified private settlement rows")
        try:
            out = summarize_private(rows)
        except (KeyError, TypeError, ValueError):
            raise SystemExit("Invalid settlement rows")
    else:
        from market_sources import finmind
        envelopes = json.load(sys.stdin)
        if not isinstance(envelopes, list) or not 1 <= len(envelopes) <= 60:
            raise SystemExit("Expected 1–60 private record/receipt envelopes")
        try:
            rows, end, seen = [], "", set()
            for x in sorted(envelopes, key=lambda e: e["record"]["entry_day"]):
                record, receipt = x["record"], x["receipt"]
                verify(record, receipt, now)
                entry, exit_day = record["entry_day"], record["exit_day"]
                if entry in seen:
                    raise ValueError("duplicate entry")
                seen.add(entry)
                if entry <= end:
                    rows.append({"entry_day": entry, "exit_day": exit_day, "status": "OVERLAPPING_EXCLUDED",
                                 "freeze_sha256": digest(record), "net_return": None, "benchmark_net_return": None})
                    continue
                end = exit_day
                rows.append(settle(record, receipt, now, finmind))
            out = {"rows": rows, "summary": summarize_private(rows)}
        except (KeyError, TypeError, ValueError, IndexError):
            raise SystemExit("Invalid private record/receipt; no result")
    print(json.dumps(out, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
