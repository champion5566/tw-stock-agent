"""Match a completed TX observation to the same monthly contract's day settlement."""
import re

from quote_quality import positive_price

OPENAPI_SOURCE = "TAIFEX DailyMarketReportFut"
DOWNLOAD_SOURCE = "TAIFEX futDataDown"


def reference(rows, previous_day, opening_day, quote, *, source=OPENAPI_SOURCE):
    if not previous_day or not opening_day or not isinstance(rows, list):
        return None
    previous_key = previous_day.replace("-", "")
    opening_key = opening_day.replace("-", "")
    observed = positive_price(quote.get("price"))
    if observed is None:
        return None

    monthly = [row for row in rows if row.get("Contract") == "TX"
               and re.fullmatch(r"[0-9]{6}", str(row.get("ContractMonth(Week)", "")))]
    month = quote.get("delivery_month")
    opening_night = [row for row in monthly if row.get("Date") == opening_key
                     and row.get("TradingSession") == "盤後"]
    matches = [row["ContractMonth(Week)"] for row in opening_night
               if positive_price(row.get("Last")) == observed]
    if month is None:
        # Historical TXFR1 snapshots didn't carry the resolved month. Require an
        # exact and unique match to the exchange night close on its trading date.
        if len(matches) != 1:
            return None
        month = matches[0]
    elif opening_night and month not in matches:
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
