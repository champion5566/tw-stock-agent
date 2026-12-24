"""Explicit data readiness, deadlines and independent delivery state."""
from datetime import datetime, time, timedelta

from instruments import REPORT_STOCKS
from quote_quality import TW, positive_price
from session_calendar import completed_session
from stock_metrics import number

CONTRACT_VERSION = "report-contract-v2"
DELIVERY_TIMES = {"morning":time(8, 40), "evening":time(23, 0)}
CUTOFF_TIMES = {"morning":time(8, 38), "evening":time(22, 58)}
US_REQUIRED = ("SP500", "NASDAQ", "SOX", "VIX", "TSM_ADR", "NVDA", "AMD", "AVGO", "MU")
ASIA_REQUIRED = {"jp":("NIKKEI225", "TOPIX", "ADVANTEST", "TOKYO_ELECTRON"),
                 "kr":("KOSPI", "KOSDAQ", "SAMSUNG", "SK_HYNIX")}


def parse_time(value):
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result.replace(tzinfo=TW) if result.tzinfo is None else result
    except (AttributeError, ValueError, TypeError):
        return None


def age_status(observation, checked, maximum):
    stamp = parse_time(observation.get("trade_time") or observation.get("latest_bar_at_taipei"))
    if positive_price(observation.get("price")) is None or stamp is None:
        return "MISSING"
    age = (checked-stamp).total_seconds()/60
    return "FUTURE_TIMESTAMP" if age < -2 else "PASS" if age <= maximum else "DELAYED" if age <= 30 else "STALE"


def cutoff_age_status(observation, checked, cutoff, maximum):
    stamp = parse_time(observation.get("trade_time") or observation.get("latest_bar_at_taipei"))
    if stamp is not None and stamp > cutoff:
        return "OBSERVATION_AFTER_CUTOFF"
    return age_status(observation, checked, maximum)


def asia_status(area, observation, delivery, cutoff):
    import exchange_calendars as calendars
    calendar = calendars.get_calendar('XTKS' if area == 'jp' else 'XKRX')
    if not calendar.is_session(cutoff.date().isoformat()):
        return 'MARKET_CLOSED'
    status = cutoff_age_status(observation, delivery, cutoff, 15)
    if status == "PASS" and observation.get("regional_selection", {}).get("selection_status") == "DELAYED_REFERENCE":
        return "DELAYED_REFERENCE"
    return status


def section(statuses, acceptable=("PASS",)):
    return {"status":"PASS" if statuses and all(x in acceptable for x in statuses.values()) else "PARTIAL",
            "items":statuses}


def evaluate(report, market, cross, checked, experiment):
    mode = report["scenario"]
    if mode == "intraday":
        stocks = {code:report["stocks"].get(code, {}).get("status", "MISSING") for code in REPORT_STOCKS}
        future = report["futures"].get("TXFR1", {})
        sections = {"required_stock_quotes":section(stocks),
                    "tx_live":section({"TXFR1":"PASS" if future.get("is_live") else "MISSING_OR_STALE"})}
        return {"version":CONTRACT_VERSION, "data_readiness":"DATA_READY" if all(s["status"] == "PASS" for s in sections.values()) else "DATA_PARTIAL",
                "sections":sections, "delivery_status":"NOT_ACKNOWLEDGED", "parent_ledger_status":"NOT_CHECKED"}
    cutoff = datetime.combine(checked.date(), CUTOFF_TIMES[mode], TW)
    delivery = datetime.combine(checked.date(), DELIVERY_TIMES[mode], TW)
    stock_items = {}
    stock_diagnostics = {}
    for code in REPORT_STOCKS:
        item = report["stocks"].get(code, {})
        daily = item.get("daily_ohlcv", {})
        row = daily.get("data") or {}
        feature = item.get("metrics", {})
        needed = [row.get(k) for k in ("open", "max", "min", "close", "Trading_Volume", "Trading_money")]
        needed += [feature.get(k) for k in ("previous_close", "amplitude_pct", "volume_ratio_5d", "volume_ratio_20d")]
        inst = feature.get("institutional", {})
        credit = feature.get("credit", {})
        needed += [inst.get(k) for k in ("foreign_net_shares", "trust_net_shares", "dealer_net_shares", "total_net_shares", "net_5d_shares")]
        needed += [credit.get(k) for k in ("margin_balance", "margin_change", "margin_change_5d", "short_balance", "short_change", "short_change_5d")]
        valid = all(item.get(key, {}).get("status") == "PASS" for key in ("daily_ohlcv", "institutional", "margin"))
        valid = valid and all(number(x) is not None for x in needed) and all(positive_price(row.get(key)) is not None for key in ("open", "max", "min", "close")) and not inst.get("dealer_components_conflict", False)
        prices = [positive_price(row.get(key)) for key in ("open", "max", "min", "close")]
        valid = valid and None not in prices
        if None not in prices:
            opened, high, low, closed = prices
            valid = valid and low <= min(opened, closed) <= max(opened, closed) <= high
        valid = valid and number(row.get("Trading_Volume")) is not None and number(row.get("Trading_money")) is not None
        if number(row.get("Trading_Volume")) is not None and number(row.get("Trading_money")) is not None:
            valid = valid and number(row["Trading_Volume"]) >= 0 and number(row["Trading_money"]) >= 0
        stock_items[code] = "PASS" if valid else "MISSING_OR_INVALID_FIELDS"
        if not valid:
            source_fields = {
                "daily_ohlcv": (row, ("open", "max", "min", "close", "Trading_Volume", "Trading_money")),
                "metrics": (feature, ("previous_close", "amplitude_pct", "volume_ratio_5d", "volume_ratio_20d")),
                "institutional": (inst, ("foreign_net_shares", "trust_net_shares", "dealer_net_shares", "total_net_shares", "net_5d_shares")),
                "margin": (credit, ("margin_balance", "margin_change", "margin_change_5d", "short_balance", "short_change", "short_change_5d")),
            }
            stock_diagnostics[code] = {
                "missing_or_non_numeric": {
                    group: [key for key in keys if number(values.get(key)) is None]
                    for group, (values, keys) in source_fields.items()
                },
                "sources": {
                    group: {key: item.get(group, {}).get(key)
                            for key in ("status", "target_session", "source_date", "source")}
                    for group in ("daily_ohlcv", "institutional", "margin")
                },
                "invalid_prices": [key for key in ("open", "max", "min", "close")
                                   if positive_price(row.get(key)) is None],
                "ohlc_out_of_order": None not in prices and not low <= min(opened, closed) <= max(opened, closed) <= high,
                "negative_activity": [key for key in ("Trading_Volume", "Trading_money")
                                      if number(row.get(key)) is not None and number(row[key]) < 0],
                "dealer_components_conflict": bool(inst.get("dealer_components_conflict")),
            }
    sections = {"required_stock_data":section(stock_items)}
    sections["required_stock_data"]["diagnostics"] = stock_diagnostics
    context = market.get("market_context", {})
    required_context = {"TAIEX":("open", "high", "low", "close", "volume", "turnover"),
                        "TPEX":("open", "high", "low", "close", "volume", "turnover"),
                        "breadth":("advances", "declines"),
                        "institutional_totals":("foreign_net_twd", "trust_net_twd", "dealer_net_twd", "total_net_twd"),
                        "margin_totals":("margin_balance", "margin_change", "short_balance", "short_change"),
                        "futures_positioning":("foreign_net_contracts",)}
    sections["market_context"] = section({name:"PASS" if context.get(name, {}).get("status") == "PASS"
        and context[name].get("source_date") == report.get("target_session_date")
        and all(number(context[name].get(key)) is not None for key in keys)
        else "NOT_COLLECTED_OR_WRONG_SESSION" for name, keys in required_context.items()})
    if mode == "morning":
        current_us = completed_session("XNYS", cutoff)
        expected_us = current_us["date"]
        expected_previous = completed_session("XNYS", datetime.fromisoformat(current_us["closed_at"])-timedelta(seconds=1))["date"]
        close_items, return_items = {}, {}
        for name in US_REQUIRED:
            obs = cross.get("us_regular_close", {}).get(name, {})
            close_items[name] = "PASS" if obs.get("status") == "PASS" and obs.get("source_date") == expected_us and obs.get("session_completed") is True and positive_price(obs.get("price")) else "MISSING_COMPLETED_SESSION_BAR"
            if close_items[name] != "PASS":
                return_items[name] = "MISSING_COMPLETED_SESSION_BAR"
            elif obs.get("change_status") != "PASS":
                return_items[name] = obs.get("change_status") or "RETURN_NOT_VERIFIED"
            elif obs.get("previous_source_date") != expected_previous or not positive_price(obs.get("previous_close")) or number(obs.get("change_pct")) is None:
                return_items[name] = "INVALID_COMPARABLE_PAIR"
            else:
                return_items[name] = "PASS"
        sections["us_regular_close"] = section(close_items)
        sections["us_regular_close"]["target_session"] = expected_us
        # Separate return quality from completed-bar readiness and model eligibility.
        # This diagnostic does not alter the section's existing status or model weights.
        sections["us_regular_close"]["return_coverage"] = section(return_items)
        sections["us_regular_close"]["return_coverage"]["target_previous_session"] = expected_previous
        sections["asia_open"] = section({f"{area}/{name}":asia_status(area, cross.get("assets", {}).get(area, {}).get(name, {}), delivery, cutoff)
                                        for area, names in ASIA_REQUIRED.items() for name in names}, acceptable=("PASS", "MARKET_CLOSED"))
        tx = cross.get("taifex", {}).get("shioaji_session_tx", {})
        stamp = parse_time(tx.get("trade_time"))
        tw_previous = completed_session("XTAI", datetime.combine(checked.date(), time(8, 40), TW))["date"]
        night_end_day = datetime.fromisoformat(tw_previous).date() + timedelta(days=1)
        end = datetime.combine(night_end_day, time(5), TW)
        valid = stamp is not None and end-timedelta(minutes=10) <= stamp <= end and checked >= end and positive_price(tx.get("price"))
        sections["tx_completed_night"] = section({"TXFR1":"PASS" if valid else "MISSING_COMPLETED_NIGHT_OBSERVATION"})
        sections["tx_completed_night"].update({"night_end_taipei":end.isoformat(), "is_live":False,
                                               "note":"Broker last-trade observation near completed night end; not an exchange-certified settlement."})
    else:
        us = cross.get("assets", {}).get("us", {})
        observed = {name: cutoff_age_status(us.get(name, {}), delivery, cutoff, 15)
                    for name in US_REQUIRED}
        if observed["VIX"] == "DELAYED":
            # Preserve the observation and disclosure; only this exact state is nonblocking.
            gate = section({**observed, "VIX": "PASS"})
            gate.update(items=observed, nonblocking_delayed=["VIX"])
        else:
            gate = section(observed)
        sections["us_intraday"] = gate
        tx = cross.get("taifex", {}).get("shioaji_live_tx", {})
        sections["tx_live"] = section({"TXFR1":cutoff_age_status(tx, delivery, cutoff, 10) if tx.get("data_kind") == "tick" else "MISSING_TICK"})
    timing = {}
    for key, payload in (("market", market), ("cross", cross)):
        stamp = parse_time(payload.get("collection_completed_at_taipei") or payload.get("fetched_at_taipei"))
        valid = stamp is not None and stamp.astimezone(TW).date() == checked.date() and stamp <= min(cutoff, checked)
        timing[key] = "PASS" if valid else "MISSING_OR_AFTER_CUTOFF"
    if mode == "morning":
        timing["collection_window"] = "PASS" if parse_time(cross.get("fetched_at_taipei")) is not None and parse_time(cross["fetched_at_taipei"]) >= datetime.combine(checked.date(), time(8, 20), TW) else "BEFORE_0820_OR_MISSING"
    else:
        started = parse_time(cross.get("fetched_at_taipei"))
        timing["collection_window"] = (
            "PASS" if started and started >= datetime.combine(checked.date(), time(22, 50), TW)
            else "BEFORE_2250_OR_MISSING"
        )
    timing["generation"] = "PASS" if checked <= cutoff else "AFTER_CUTOFF"
    sections["cutoff"] = section(timing)
    ready = all(s["status"] == "PASS" for s in sections.values())
    return {"version":CONTRACT_VERSION, "data_readiness":"DATA_READY" if ready else "DATA_PARTIAL",
            "required_stocks":list(REPORT_STOCKS), "sections":sections,
            "cutoff_taipei":cutoff.isoformat(), "delivery_target_taipei":delivery.isoformat(),
            "execution_kind":"PREVIEW" if experiment else "SCHEDULED_PREPARATION",
            "parent_ledger_status":"NOT_CHECKED", "delivery_status":"NOT_ACKNOWLEDGED",
            "limitations":["GitHub/ChatGPT schedules are best effort; completion is not user delivery acknowledgment.",
                           "TOPIX_ETF_PROXY is an ETF proxy, not TOPIX index points.",
                           "Exchange calendars may omit ad-hoc closures; missing expected source data stays partial."]}
