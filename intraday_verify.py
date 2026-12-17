"""Verify locked opening forecasts with same-session, provisional quote evidence."""
import argparse
from datetime import date, datetime, time, timedelta
import json
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from subprocess import CalledProcessError

from instruments import REPORT_STOCKS, WATCH_STOCKS
from opening_baseline import settle
from quote_quality import TW, positive_price, quote_status

GRADE = "PROVISIONAL_INTRADAY_SETTLED"
MODELS = ("V0-CARRY", "V1-TX-ZERO-BASIS", "V2-CROSS-BLEND", "V3-SHRINK-075")
WINDOWS = {"post_open": (time(9, 5), time(9, 15)), "midday": (time(12, 20), time(12, 35))}


def taipei(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("Expected a timezone-aware timestamp")
    return stamp.astimezone(TW)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(body)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def quote_at(row, checked, earliest=time(9)):
    try:
        stamp = taipei(row["trade_time"])
    except (KeyError, TypeError, ValueError):
        return False
    return (row.get("status") == "PASS" and stamp.date() == checked.date()
            and stamp.time() >= earliest and stamp <= checked
            and quote_status(row.get("price"), stamp, checked) == "PASS")


def tx_open(quotes, checked):
    # A later snapshot's generic "open" can refer to the overnight session.
    # Only a specifically timestamped regular-session opening observation qualifies.
    future = quotes.get("futures", {}).get("TXFR1", {})
    row = future.get("open_0845") or future
    price = row.get("price") if row is not future else (
        future.get("open") if future.get("data_kind") == "tick" else None)
    try:
        stamp = taipei(row["trade_time"])
    except (KeyError, TypeError, ValueError):
        return None
    if (stamp.date() == checked.date() and stamp.hour == 8 and stamp.minute == 45
            and stamp <= checked and row.get("source", "").startswith("Shioaji")
            and row.get("status") == "PASS"):
        value = positive_price(price)
        if value is not None:
            return {"price": value, "source": row["source"], "trade_time": stamp.isoformat()}
    return None


def stock_quotes(quotes, checked):
    rows = quotes.get("quotes", {})
    result = {}
    for code in (*REPORT_STOCKS, *WATCH_STOCKS):
        row = rows.get(code, {})
        if not quote_at(row, checked):
            result[code] = {"status": "MISSING_CURRENT_QUOTE", "price": None, "volume": None}
            continue
        raw = row.get("total_volume", row.get("volume_raw"))
        try:
            volume = float(raw)
            volume = volume if isfinite(volume) and volume >= 0 else None
        except (TypeError, ValueError, OverflowError):
            volume = None
        result[code] = {"status": "PASS", "price": positive_price(row.get("price")),
                        "volume": volume, "volume_unit": row.get("units", {}).get("volume", "provider_native"),
                        "source": row.get("source"), "trade_time": row["trade_time"]}
    return result


def hypothesis_checks(research, previous_day, stocks):
    if not research or research.get("trade_date") != previous_day:
        return []
    rows = []
    for item in research.get("hypotheses", []):
        if item.get("status") != "UNTESTED" or item.get("observed_on") != previous_day:
            continue
        code = item.get("code")
        features = research.get("features", {}).get(code, {})
        reference = positive_price(features.get("latest_close")) if features.get("daily_source_date") == previous_day else None
        price = stocks.get(code, {}).get("price")
        direction = {"PRICE_VOLUME_EXPANSION": 1, "SELL_PRESSURE_ALERT": -1}.get(item.get("label"))
        change = price / reference - 1 if price is not None and reference is not None else None
        status = "INSUFFICIENT_EVIDENCE"
        if change is not None and direction is not None:
            status = ("INTRADAY_CONFIRMING" if change * direction > 0 else
                      "INTRADAY_REVERSING" if change * direction < 0 else "INTRADAY_FLAT")
        rows.append({"id": item.get("id"), "code": code, "label": item.get("label"),
                     "prior_close": reference, "current_price": price,
                     "return_pct": 100 * change if change is not None else None, "status": status})
    return rows


def yahoo_minutes(ticker, day, *, latest=False):
    """One Taiwan-day observation window, with exchange timestamps normalized to Taipei."""
    import yfinance as yf

    window = {"period": "1d"} if latest else {
        "start": day, "end": (date.fromisoformat(day) + timedelta(days=1)).isoformat()}
    bars = yf.Ticker(ticker).history(**window, interval="1m", prepost=False,
                                      auto_adjust=False, raise_errors=True, timeout=8)
    for index, row in bars.iterrows():
        if index.tzinfo is None:
            continue
        observed = index.to_pydatetime().astimezone(TW)
        if observed.date().isoformat() == day and time(9) <= observed.time() <= time(13, 30):
            yield observed, row


def yahoo_taiex(day):
    """Use the opening and latest timestamped one-minute bars for the preview."""
    eligible = list(yahoo_minutes("^TWII", day, latest=True))
    if not eligible or eligible[0][0].time() != time(9):
        return {"status": "NO_SAME_SESSION_OPEN", "source": "Yahoo Finance ^TWII"}
    observed, last = eligible[-1]
    return {"source": "Yahoo Finance ^TWII", "status": "PASS", "quote_grade": "DELAYED_PREVIEW",
            "open": positive_price(eligible[0][1]["Open"]), "price": positive_price(last["Close"]),
            "trade_time": observed.isoformat()}


def taiex_usable(row, checked):
    if positive_price(row.get("open")) is None or row.get("source") not in (
        "TWSE_MIS", "Shioaji_TAIEX", "Yahoo Finance ^TWII"
    ):
        return False
    if row.get("source") != "Yahoo Finance ^TWII":
        return quote_at(row, checked)
    try:
        observed = taipei(row["trade_time"])
    except (TypeError, ValueError, KeyError):
        return False
    return (row.get("status") == "PASS" and row.get("quote_grade") == "DELAYED_PREVIEW"
            and observed.date() == checked.date() and time(9) <= observed.time() <= time(13, 30)
            and observed <= checked and positive_price(row.get("price")) is not None)


def collect_taiex(mis, broker, yahoo, clock):
    """Preserve the stock payload even when the TAIEX source falls back."""
    diagnostics = []
    quotes = {}
    day = clock().date().isoformat()

    def load_mis():
        quotes.update(mis())
        return quotes.get("TAIEX", {})
    for source, load in (("TWSE_MIS", load_mis), ("Shioaji_TAIEX", broker),
                         ("Yahoo Finance ^TWII", lambda: yahoo(day))):
        try:
            row = load()
        except Exception as exc:
            code = getattr(exc, "code", None)
            diagnostics.append({"source": source, "status": f"HTTP_{code}" if code else type(exc).__name__})
            continue
        accepted = taiex_usable(row, clock())
        diagnostics.append({"source": source, "status": row.get("status"), "accepted": accepted})
        if accepted:
            return {"quotes": {**quotes, "TAIEX": row}, "taiex_attempts": diagnostics}
    return {"quotes": quotes, "taiex_attempts": diagnostics}


def load_prediction(root, day, ref=None):
    """Read a lock first; a Markdown original can only feed a provisional preview."""
    from report_handoff import git, original, prediction, qualify

    lock = f"ledger/opening/{day}.json"
    markdown = f"predictions/{day}/morning.md"
    if ref is not None:
        revision = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        paths = set(git("ls-tree", "-r", "--name-only", revision, "--", lock, markdown).splitlines())
        if lock in paths:
            return {**json.loads(git("show", f"{revision}:{lock}")), "source_kind": "LOCKED_OPENING_LEDGER"}
        if markdown not in paths:
            return None
        qualified, _ = qualify(revision, day, original(revision, markdown))
        return {**qualified, "source_kind": "MORNING_MARKDOWN_FALLBACK"} if qualified else None
    path = root / lock
    if path.exists():
        return {**read_json(path), "source_kind": "LOCKED_OPENING_LEDGER"}
    path = root / markdown
    if not path.exists():
        return None
    body = path.read_text(encoding="utf-8")
    if f"OPEN-{day.replace('-', '')}-AM" not in body:
        return None
    try:
        return {**prediction(body), "date": day, "source_kind": "MORNING_MARKDOWN_FALLBACK",
                "original_ref": markdown}
    except (TypeError, ValueError):
        return None


def verify(ledger, quotes, checked, window, research=None, previous_day=None):
    day = checked.date().isoformat()
    result = {"date": day, "checked_at_taipei": checked.isoformat(), "window": window}
    if ledger is None:
        return {**result, "status": "NO_LOCKED_OPENING_LEDGER"}
    if ledger.get("date") != day:
        return {**result, "status": "INVALID_LOCKED_OPENING_LEDGER"}
    source_kind = ledger.get("source_kind", "LOCKED_OPENING_LEDGER")
    result = {**result, "source_kind": source_kind, "taiex_attempts": quotes.get("taiex_attempts", []),
              "formal_sample_eligible": False}
    index = quotes.get("quotes", {}).get("TAIEX", {})
    opening = positive_price(index.get("open"))
    if not taiex_usable(index, checked):
        return {**result, "status": "NO_VALID_INTRADAY_TAIEX"}
    try:
        fallback = source_kind == "MORNING_MARKDOWN_FALLBACK"
        if not fallback:
            generated = taipei(ledger["generated_at_taipei"])
            if generated.date() != checked.date() or not time(8, 20) <= generated.time() <= time(8, 38):
                raise ValueError("Ledger was not generated in the lock window")
        previous = ledger["previous_close"]
        models = ledger["models"]
        if "V0-CARRY" not in models or not set(models) <= set(MODELS):
            raise ValueError("Invalid model keys")
        scores = {key: settle(models[key]["center"], opening, previous)
                  for key in MODELS if not fallback or key in models}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {**result, "status": "INVALID_LOCKED_OPENING_LEDGER"}
    current = positive_price(index["price"])
    tx_evidence = tx_open(quotes, checked)
    tx = tx_evidence["price"] if tx_evidence else None
    gap = opening - previous
    actual_return = 100 * gap / previous
    v2 = models.get("V2-CROSS-BLEND")
    v2_return = 100 * (v2["center"] - previous) / previous if v2 else None
    stocks = stock_quotes(quotes, checked)
    return {**result, "status": GRADE, "evidence_grade": GRADE, "formal_sample_eligible": False,
            "model_revision": ledger.get("model_revision"), "run_id": ledger.get("run_id"),
            "original_ref": ledger.get("original_ref"),
            "previous_close": previous, "taiex_open": opening, "taiex_current": current,
            "taiex_evidence": {"source": index["source"], "trade_time": index["trade_time"],
                               "age_seconds": round((checked - taipei(index["trade_time"])).total_seconds(), 1),
                               "quote_grade": index.get("quote_grade", "SAME_SESSION_OBSERVATION")},
            "tx_0845_open": tx, "tx_0845_evidence": tx_evidence, "realized_opening_basis": tx - opening if tx is not None else None,
            "intraday_fade_ratio": (current - opening) / gap if abs(gap) >= 10 else None,
            "actual_open_return_pct": actual_return, "v2_predicted_return_pct": v2_return,
            "v2_realized_shrink_ratio": actual_return / v2_return if v2_return is not None and abs(v2_return) >= 0.3 else None,
            "scores": scores, "stocks": stocks, "hypotheses": hypothesis_checks(research, previous_day, stocks)}


def write_result(out, result, checked):
    directory = out / result["date"]
    path = directory / f"intraday-verify-{checked:%H%M}.json"
    latest = directory / "intraday-verify-latest.json"
    # A delayed invocation cannot replace a newer observation from the same minute
    # or move the latest pointer back from a later run.
    for dest in (path, latest):
        if not dest.exists() or taipei(read_json(dest)["checked_at_taipei"]) <= checked:
            atomic_json(dest, result)
    return path


def summary(result):
    lines = [f"### {result['date']} {result['window']} — {result['status']}"]
    if result["status"] != GRADE:
        return "\n".join(lines)
    lines += ["", "| Model | Signed error | Absolute error |", "|---|---:|---:|"]
    lines.extend(f"| {key} | {row['signed_error']:.2f} | {row['absolute_error']:.2f} |"
                 for key, row in result["scores"].items())
    lines += ["", "| Diagnostic | Result |", "|---|---|"]
    for field in ("realized_opening_basis", "intraday_fade_ratio", "v2_realized_shrink_ratio"):
        value = result[field]
        lines.append(f"| {field} | {value:.4f} |" if value is not None else f"| {field} | unavailable |")
    lines.extend(f"| {row['id']} | {row['status']} |" for row in result["hypotheses"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument("--ledger-root", type=Path, default=Path("."))
    parser.add_argument("--data-ref", help="Read an immutable snapshot commit, including its published Markdown")
    parser.add_argument("--ignore-window", action="store_true", help="Allow a sandbox preview in regular Taiwan trading hours")
    parser.add_argument("--quotes", type=Path, help="Saved collect_intraday-shaped JSON for offline runs")
    parser.add_argument("--at", help="Observation time, ISO 8601 with offset, used with --quotes")
    args = parser.parse_args()
    if args.at and not args.quotes:
        parser.error("--at requires --quotes")
    checked = taipei(args.at) if args.at else datetime.now(TW)
    day = checked.date().isoformat()
    window = next((name for name, (start, end) in WINDOWS.items() if start <= checked.time().replace(second=0, microsecond=0) <= end), None)
    if not window and args.ignore_window and time(9) <= checked.time() <= time(13, 30):
        from session_calendar import calendar
        if calendar("XTAI").is_session(day):
            window = "adhoc_preview"
    if not window:
        print(f"{day} OUTSIDE_VERIFICATION_WINDOW")
        return
    try:
        ledger = load_prediction(args.ledger_root, day, args.data_ref)
    except (CalledProcessError, ValueError, OSError) as exc:
        parser.error(f"Unable to read prediction input: {type(exc).__name__}")
    quotes = {}
    research = previous_day = None
    if ledger is not None:
        if args.quotes:
            quotes = read_json(args.quotes)
        else:
            from collect_intraday import mis
            from shioaji_quotes import taiex_index_snapshot
            quotes = collect_taiex(mis, taiex_index_snapshot, yahoo_taiex, lambda: datetime.now(TW))
            saved = args.out / day / "intraday.json"
            if saved.exists():
                quotes["futures"] = read_json(saved).get("futures", {})
            checked = datetime.now(TW)
        from session_calendar import completed_session
        previous_day = completed_session("XTAI", checked)["date"]
        prior = args.out / previous_day / "research-evening.json"
        if prior.exists():
            research = read_json(prior)
    result = verify(ledger, quotes, checked, window, research, previous_day)
    write_result(args.out, result, checked)
    print(summary(result))


if __name__ == "__main__":
    main()
