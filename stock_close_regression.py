"""Read-only, exact-session comparison against TWSE official daily closes."""
import argparse
from datetime import date
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from instruments import STOCKS
from report_output_quality import canonical_closes

SYMBOLS = ("006208", "00631L")
ALL_URL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
TPEX_URL = "https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingStock"
MONTH_URL = "https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY"


def source_date(value):
    parts = re.fullmatch(r"(\d{2,4})[-/]?(\d{2})[-/]?(\d{2})", str(value).strip())
    if parts:
        year, month, day = map(int, parts.groups())
        try:
            return date(year + 1911 if len(parts[1]) < 4 else year, month, day).isoformat()
        except ValueError:
            pass
    return None


def monthly_rows(code, payload):
    if payload.get("stat") == "OK":
        fields = [field.strip() for field in payload.get("fields", [])]
        if "日期" in fields and "收盤價" in fields:
            day, close = fields.index("日期"), fields.index("收盤價")
            for row in payload.get("data") or []:
                if len(row) > max(day, close):
                    yield {"Code": code, "Date": row[day], "ClosingPrice": row[close]}


def official_prices(rows, code):
    prices = {}
    for row in rows:
        if not isinstance(row, dict) or str(row.get("Code", "")).strip() != code:
            continue
        day = source_date(row.get("Date"))
        try:
            price = Decimal(str(row.get("ClosingPrice")).replace(",", ""))
        except InvalidOperation:
            continue
        if day and price.is_finite() and price > 0:
            prices.setdefault(day, set()).add(price)
    return prices


def verify_official_closes(bundle, official_rows, symbols=SYMBOLS):
    """Accept OpenAPI rows or a mapping from symbol to raw STOCK_DAY payload."""
    target = bundle.get("target_session_date")
    symbols = tuple(symbols)
    reported = canonical_closes(bundle, symbols)
    checks = {}
    for code in symbols:
        rows = (monthly_rows(code, official_rows.get(code, {}))
                if isinstance(official_rows, dict) else official_rows)
        prices = official_prices(rows, code)
        observed = target if target in prices else max(prices, default=None)
        candidates = prices.get(observed, set())
        official = next(iter(candidates)) if len(candidates) == 1 else None
        value = reported.get(code)
        diff = abs(value - official) if value is not None and official is not None and observed == target else None
        if not target or source_date(target) != target:
            reason = "INVALID_TARGET_DATE"
        elif value is None:
            reason = "MISSING_EXACT_SESSION_REPORTED_CLOSE"
        elif observed != target:
            reason = "OFFICIAL_DATE_MISMATCH" if observed else "MISSING_OFFICIAL_CLOSE"
        elif official is None:
            reason = "CONFLICTING_OFFICIAL_CLOSES"
        elif diff > Decimal("0.01"):
            reason = "CLOSE_MISMATCH"
        else:
            reason = None
        checks[code] = {
            "status": "FAIL" if reason else "PASS", "reason": reason,
            "reported": str(value) if value is not None else None,
            "official": str(official) if official is not None else None,
            "diff": str(diff) if diff is not None else None, "source_date": observed,
        }
    return {"status": "PASS" if checks and all(c["status"] == "PASS" for c in checks.values()) else "FAIL",
            "target_session_date": target, "symbols": checks}


def read_json(url):
    for attempt in range(2):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as response:
                return json.load(response, parse_float=Decimal)
        except OSError as exc:
            if attempt or (isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504)):
                raise


def tpex_monthly_rows(code, payload):
    if str(payload.get("code")) != code:
        return []
    tables = payload.get("tables") or []
    return [row for table in tables for row in monthly_rows(code, {
        "stat": "OK",
        "fields": ["收盤價" if "".join(field.split()) == "收盤" else "".join(field.split())
                   for field in table.get("fields", [])],
        "data": table.get("data"),
    })]


def load_official_closes(day, symbols=SYMBOLS):
    """Return normalized official rows, endpoint attribution and transport errors."""
    if not day or source_date(day) != day:
        raise ValueError("Expected an ISO target_session_date")
    rows, sources, errors = [], {}, {}
    try:
        rows = read_json(ALL_URL)
        if not isinstance(rows, list):
            raise ValueError("Expected a list from STOCK_DAY_ALL")
    except (OSError, ValueError) as exc:
        errors[ALL_URL] = str(exc)
        rows = []
    for code in symbols:
        if STOCKS.get(code) == "otc":
            url = TPEX_URL + "?" + urlencode({"code": code, "date": day.replace("-", "/"), "response": "json"})
            rows = [row for row in rows if not isinstance(row, dict) or str(row.get("Code", "")).strip() != code]
            try:
                otc = tpex_monthly_rows(code, read_json(url))
                if not otc:
                    raise ValueError("No usable TPEx rows")
                rows.extend(otc)
                sources[code] = url
            except (OSError, ValueError, AttributeError, TypeError) as exc:
                errors[url] = str(exc)
            continue
        primary = official_prices(rows, code)
        if day in primary:
            sources[code] = ALL_URL
            continue
        url = MONTH_URL + "?" + urlencode({"date": day[:7].replace("-", "") + "01",
                                            "stockNo": code, "response": "json"})
        try:
            monthly = list(monthly_rows(code, read_json(url)))
            if not monthly:
                raise ValueError("No usable STOCK_DAY rows")
            monthly_dates = official_prices(monthly, code)
            if day in monthly_dates or (monthly_dates and max(monthly_dates) > max(primary, default="")):
                sources[code] = url
                rows = [row for row in rows if not isinstance(row, dict) or str(row.get("Code", "")).strip() != code]
                rows.extend(monthly)
        except (OSError, ValueError, AttributeError, TypeError) as exc:
            errors[url] = str(exc)
        if code not in sources and primary:
            sources[code] = ALL_URL
    return rows, sources, errors


def audit_closes(bundle, loader, symbols=SYMBOLS):
    try:
        rows, sources, errors = loader(bundle.get("target_session_date"))
    except (OSError, ValueError) as exc:
        rows, sources, errors = [], {}, {"loader": str(exc)}
    result = verify_official_closes(bundle, rows, symbols)
    return {**result, "sources": sources, "source_errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    result = audit_closes(json.loads(args.bundle.read_text(encoding="utf-8"), parse_float=Decimal), load_official_closes)
    print(json.dumps(result, indent=2))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
