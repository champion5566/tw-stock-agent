"""Match a completed TX observation to the same monthly contract's day settlement."""
import re

from quote_quality import positive_price

OPENAPI_SOURCE = "TAIFEX DailyMarketReportFut"
DOWNLOAD_SOURCE = "TAIFEX futDataDown"


def monthly_tx(rows):
    if not isinstance(rows, list):
        return []
    return [row for row in rows if row.get("Contract") == "TX"
            and re.fullmatch(r"[0-9]{6}", str(row.get("ContractMonth(Week)", "")))]


def matched_month(monthly, opening_day, quote, observed):
    month = quote.get("delivery_month")
    opening_night = [row for row in monthly if row.get("Date") == opening_day.replace("-", "")
                     and row.get("TradingSession") == "盤後"]
    matches = [row["ContractMonth(Week)"] for row in opening_night
               if positive_price(row.get("Last")) == observed]
    if month is None:
        # Historical TXFR1 snapshots didn't carry the resolved month. Require an
        # exact and unique match to the exchange night close on its trading date.
        return matches[0] if len(matches) == 1 else None
    return month if not opening_night or month in matches else None


def reference(rows, previous_day, opening_day, quote, *, source=OPENAPI_SOURCE):
    if not previous_day or not opening_day or not isinstance(rows, list):
        return None
    previous_key = previous_day.replace("-", "")
    observed = positive_price(quote.get("price"))
    if observed is None:
        return None
    monthly = monthly_tx(rows)
    month = matched_month(monthly, opening_day, quote, observed)
    if month is None:
        return None

    prices = [positive_price(row.get("SettlementPrice")) for row in monthly
              if row.get("Date") == previous_key and row.get("TradingSession") == "一般"
              and row["ContractMonth(Week)"] == month]
    if len(prices) != 1 or prices[0] is None:
        return None
    return {
        "status": "PASS",
        "price": prices[0],
        "source": source,
        "source_date": previous_day,
        "delivery_month": month,
        "night_price": observed,
        "contract_match": "broker_delivery_month" if quote.get("delivery_month") else "unique_exchange_night_close",
    }


def dated_rows(day, *, timeout=8):
    """Fetch the official daily download form's date-scoped TX CSV."""
    import csv
    import io
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen

    params = urlencode({"down_type": "1", "commodity_id": "TX", "commodity_id2": "",
                        "queryStartDate": day.replace("-", "/"), "queryEndDate": day.replace("-", "/")})
    request = Request("https://www.taifex.com.tw/cht/3/futDataDown", data=params.encode(),
                      headers={"User-Agent": "Mozilla/5.0",
                               "Referer": "https://www.taifex.com.tw/cht/3/futDailyMarketView"})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp950")
    fields = {"交易日期": "Date", "契約": "Contract", "到期月份(週別)": "ContractMonth(Week)",
              "收盤價": "Last", "結算價": "SettlementPrice", "交易時段": "TradingSession"}
    reader = csv.DictReader(io.StringIO(text))
    if not fields.keys() <= set(reader.fieldnames or ()):
        raise ValueError("TAIFEX response lacks the expected CSV columns")
    rows = [{field: (row[key] or "").strip() for key, field in fields.items()} for row in reader]
    for row in rows:
        row["Date"] = row["Date"].replace("/", "")
    return rows


def resolve(rows, previous_day, opening_day, quote, loader=dated_rows):
    """Resolve from OpenAPI first and never substitute an older settlement."""
    result = reference(rows, previous_day, opening_day, quote)
    if result:
        return result, {"status": "PASS", "provenance": "TAIFEX_OPENAPI"}
    diagnostics = {"status": "MISSING", "provenance": "TAIFEX_DATED_CSV"}
    observed = positive_price(quote.get("price"))
    if not previous_day or not opening_day or observed is None:
        return None, {**diagnostics, "reason": "MISSING_CONTRACT_OR_NIGHT_PRICE"}
    month = matched_month(monthly_tx(rows), opening_day, quote, observed)
    if month is None:
        return None, {**diagnostics, "reason": "UNVERIFIED_CONTRACT_MONTH"}
    try:
        dated = loader(previous_day)
        result = reference(dated, previous_day, opening_day, {**quote, "delivery_month": month},
                           source=DOWNLOAD_SOURCE)
    except (OSError, ValueError) as exc:
        return None, {**diagnostics, "reason": type(exc).__name__}
    if result and not quote.get("delivery_month"):
        result["contract_match"] = "unique_exchange_night_close"
    return result, {**diagnostics, "status": "PASS" if result else "MISSING"}
