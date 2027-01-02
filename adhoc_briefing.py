"""Deterministic, read-only market briefing for a manually requested snapshot.

Optional --candidates accepts 1–3 codes for a separate candidate-only sandbox,
without US/futures/broker calls. Existing report/watchlist stays unchanged.
Optional --filing CODE=https://... is a user reference, not verified evidence.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
import json
from pathlib import Path
from statistics import mean
import re
import subprocess
from urllib.error import HTTPError
from urllib.parse import urlsplit

from alpaca_quotes import fetch_iex_snapshots
from calibration_tracker import track
from collect_cross_market import ASSETS, observe, regular_close
from collect_market import latest
from factor_scoring import (factor_card, factor_cards, history, qualified_factor_stocks,
                            snapshot_clock, snapshot_factor_session, window_closes)
from futures_settlement import OPENAPI_SOURCE, reference
from instruments import REPORT_STOCKS, WATCH_STOCKS
from intraday_verify import atomic_json, taipei
from market_sources import FINMIND_URL, finmind, http_json
from opening_baseline import forecast
from quote_quality import TW, positive_price, quote_status
from session_calendar import calendar, completed_session
from shioaji_quotes import collect_quotes
from stock_metrics import delta, flows, metrics, number, rows_to

WATERMARK = "⚠️ AD_HOC_SANDBOX_ONLY｜非正式帳本，僅供盤前／週末戰略參考"
US_NAMES = ("SP500", "NASDAQ", "SOX", "VIX", "TSM_ADR", "NVDA", "AMD", "AVGO",
            "MU", "GOOG", "TSLA", "QQQ", "TLT")
US_SYMBOLS = {name: ticker for group in ASSETS["us"].values()
              for name, ticker in group.items() if name in US_NAMES}
CODES = REPORT_STOCKS + WATCH_STOCKS
TX_URL = "https://openapi.taifex.com.tw/v1/DailyMarketReportFut"
MODEL_NAMES = ("V0-CARRY", "V1-TX-ZERO-BASIS", "V2-CROSS-BLEND", "V3-SHRINK-075")


def call(reader, *args, **kwargs):
    try:
        return reader(*args, **kwargs), None
    except Exception as exc:
        # Some providers put request URLs/credentials in exception messages.
        kind = f"HTTP {exc.code}" if isinstance(exc, HTTPError) else type(exc).__name__
        return None, kind


def stamp(value):
    try:
        return taipei(value)
    except (TypeError, ValueError):
        return None


def git(*args):
    return subprocess.check_output(["git", *args], text=True, stderr=subprocess.DEVNULL)


def snapshot_reader(root, ref):
    if root:
        root = root.resolve()
        try:
            anchor = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                             text=True, stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            anchor = str(root)
        return {str(p.relative_to(root)) for p in root.rglob("*.json") if ".git" not in p.parts}, (
            lambda path: json.loads((root / path).read_bytes())), anchor
    anchor = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
    return set(git("ls-tree", "-r", "--name-only", anchor).splitlines()), (
        lambda path: json.loads(git("show", f"{anchor}:{path}"))), anchor


def snapshot_inputs(paths, read, now, tw_day):
    days = sorted({p.split("/")[0] for p in paths
                   if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.split("/")[0])
                   and p.split("/")[0] <= now.date().isoformat()}, reverse=True)[:5]
    reports = []
    for path in sorted(paths):
        if re.fullmatch(r"reports/\d{4}-\d{2}-\d{2}/(?:morning|evening)\.json", path):
            reports.append(path)
    contexts = []
    for path in reversed(reports[-12:]):
        data = read(path)
        row = data.get("market_context", {}).get("TAIEX", {})
        checked = stamp(data.get("generated_at_taipei"))
        day = row.get("source_date")
        if (row.get("status") == "PASS" and day and day <= tw_day and checked and checked <= now
                and positive_price(row.get("close")) is not None):
            contexts.append((day, checked, path, row))
    if contexts:
        day, _, path, row = max(contexts, key=lambda item: item[:2])
        tw = {"date": day, "close": positive_price(row["close"]) if day == tw_day else None, "source_path": path,
              "freshness": "CLOSED_BAR" if day == tw_day else "DELAYED"}
    else:
        tw = {"date": None, "close": None, "source_path": None, "freshness": "UNAVAILABLE"}

    tx_rows, tx_quotes, us, completed_us = [], [], {}, {}
    for day in days:
        for slot in ("cross-evening", "cross-nightclose", "cross-morning"):
            path = f"{day}/{slot}.json"
            if path not in paths:
                continue
            data = read(path)
            received = stamp(data.get("collection_completed_at_taipei") or data.get("fetched_at_taipei"))
            if not received or received > now:
                continue
            for name, row in data.get("assets", {}).get("us", {}).items():
                observed = stamp(row.get("trade_time_utc") or row.get("latest_bar_at_taipei"))
                if observed and observed <= now and (name not in us or observed > us[name][0]):
                    us[name] = (observed, row, path)
            for name, row in data.get("us_regular_close", {}).items():
                closed = stamp(row.get("cash_session_closed_at"))
                if (row.get("status") == "PASS" and row.get("session_completed") is True
                        and closed and closed <= received and positive_price(row.get("price")) is not None):
                    completed_us.setdefault((name, row.get("source_date")), row)
            official = data.get("taifex", {}).get("official_daily_market_futures", {})
            if official.get("status") == "PASS":
                tx_rows.extend(official.get("data") or [])
            for field in ("shioaji_live_tx", "shioaji_session_tx"):
                row = data.get("taifex", {}).get(field, {})
                if row:
                    tx_quotes.append({**row, "source_path": path})

    research, research_path = {}, None
    for day in days:
        path = f"{day}/research-evening.json"
        if path not in paths:
            continue
        data = read(path)
        created = stamp(data.get("created_at_taipei"))
        if (data.get("trade_date") == day and day <= tw_day and created and created <= now
                and any(f.get("daily_source_date") == day and f.get("daily_status") == "PASS"
                        for f in data.get("features", {}).values())):
            research, research_path = data, path
            break

    target = tw["date"]
    cards, closes, cards_path = {}, {}, None
    if target and research.get("trade_date") == target:
        cards = research.get("factor_cards", {})
        if any(card.get("source_date") == target for card in cards.values()):
            closes = {code: positive_price(row.get("latest_close"))
                      for code, row in research["features"].items() if row.get("daily_source_date") == target}
            cards_path = research_path
    if target:
        # The collection partition can be a day newer than the completed
        # trading session, especially for full-history cross-midnight runs.
        candidates = sorted(p for p in paths if p.split("/")[0] in days and
                            re.fullmatch(r"\d{4}-\d{2}-\d{2}/(?:observations/(?:evening|morning)/[^/]+|evening|morning)\.json", p))
        preferred, eligible = None, sum(card.get("source_date") == target and card.get("bars_available", 0) >= 60
                                        for card in cards.values())
        for path in candidates:
            data = read(path)
            checked = stamp(data.get("collection_completed_at_taipei") or data.get("fetched_at_taipei"))
            if not checked or checked > now:
                continue
            stocks = data.get("stocks", {})
            prices, complete = {}, 0
            for code in CODES:
                item = stocks.get(code, {}).get("daily_ohlcv", {})
                current = item.get("data") or {}
                if (item.get("status") in ("PASS", "PRIOR_SESSION") and item.get("source_date") == target
                        and current.get("date") == target and (close := positive_price(current.get("close"))) is not None):
                    prices[code] = close
                    history = rows_to(item, target)
                    complete += len(history) >= 60 and history[-1]["date"] == target
            if prices:
                rank = (complete, len(prices), "/observations/" not in path, checked, path)
                if preferred is None or rank > preferred[0]:
                    preferred = (rank, stocks, prices, path)
        if preferred and (not cards_path or preferred[0][:2] >= (eligible, sum(v is not None for v in closes.values()))):
            _, stocks, closes, cards_path = preferred
            cards = factor_cards({code: stocks[code] for code in closes}, target)
    return {"taiwan": tw, "tx_rows": tx_rows, "tx_quotes": tx_quotes, "us_snapshot": us,
            "us_completed": completed_us, "research_path": research_path, "research": research,
            "cards": cards, "cards_path": cards_path,
            "closes": closes, "scoreboard": read("ledger/model_scoreboard.json") if "ledger/model_scoreboard.json" in paths else {}}


def us_quote(active, bar, now, market_open, previous):
    when = stamp(active.get("trade_time_utc") or active.get("latest_bar_at_taipei"))
    price = positive_price(active.get("price"))
    closed = stamp(bar.get("cash_session_closed_at"))
    close = positive_price(bar.get("price"))
    regular = (bar.get("status") == "PASS" and bar.get("source_date") == previous
               and closed and closed <= now and close is not None)
    completed = ({"price": close, "change_pct": number(bar.get("change_pct")) if bar.get("change_status") == "PASS" else None,
                  "timestamp": closed.isoformat(), "source": bar.get("source")} if regular else None)
    can_show = (market_open and when and when <= now and price is not None and active.get("status") == "PASS"
                and calendar("XNYS").is_open_on_minute(when.replace(second=0, microsecond=0)))
    live = can_show and active.get("is_live") is True and quote_status(price, when, now) == "PASS"
    # Yahoo marks 5-minute bars by bar start. A feed delayed by 15 minutes
    # can put that start up to another 5 minutes behind the report clock.
    delayed = (can_show and "yahoo" in str(active.get("source", "")).lower()
               and now - when <= timedelta(minutes=20))
    if live or delayed:
        change = (price / close - 1) * 100 if regular else None
        return {"price": price, "change_pct": change, "freshness": "LIVE_INTRADAY" if live else "DELAYED",
                "timestamp": when.isoformat(), "source": active.get("source"),
                "change_basis": "observed price versus prior completed regular close" if change is not None else None,
                "completed_reference": completed}
    if not market_open and completed:
        return {**completed, "freshness": "CLOSED_BAR", "change_basis": "completed regular close to close"}
    return {"price": None, "change_pct": None, "freshness": "DELAYED" if when and when <= now else "UNAVAILABLE",
            "timestamp": when.isoformat() if when and when <= now else None, "source": active.get("source"),
            "completed_reference": completed}


def collect_us(now, market_open, previous, archived, archived_bars):
    iex, error = call(fetch_iex_snapshots, [ticker for ticker in US_SYMBOLS.values() if not ticker.startswith("^")]) if market_open else ({}, None)
    iex = (iex or {}).get("quotes", {})

    def fetch(name):
        ticker = US_SYMBOLS[name]
        active = iex.get(ticker, {})
        issue = []
        if market_open and active.get("status") != "PASS":
            active, failure = call(observe, ticker)
            active = active or {}
            if failure:
                issue.append(f"Yahoo 5m {failure}")
        bar, failure = call(regular_close, ticker, now)
        if failure:
            issue.append(f"Yahoo 1d {failure}")
        if not bar or bar.get("status") != "PASS":
            bar = archived_bars.get((name, previous), {})
        if not active and name in archived:
            _, old, path = archived[name]
            # Always label persisted quotes as archived, even when a provider
            # marked its original observation live.
            active = {**old, "is_live": False, "source": f"{old.get('source') or 'unknown source'} (published snapshot {path})"}
        result = us_quote(active, bar or {}, now, market_open, previous)
        result["diagnostics"] = issue
        return name, result

    with ThreadPoolExecutor(max_workers=5) as pool:
        quotes = dict(pool.map(fetch, US_NAMES))
    return quotes, error


def tx_clock(now, trading_date):
    clock = now.time()
    day = now.date()
    if clock < time(5):
        day -= timedelta(days=1)
    if (clock >= time(15) or clock < time(5)) and trading_date(day.isoformat()):
        return "NIGHT_SESSION", datetime.combine(day, time(15), TW)
    if time(8, 45) <= clock < time(13, 45) and trading_date(day.isoformat()):
        return "DAY_SESSION", datetime.combine(day, time(8, 45), TW)
    return "CLOSED", None


def tx_quote(now, market, session_start, broker, archived, official, settlement_day, archived_official=()):
    candidates = []
    for row in [broker, *archived]:
        observed = stamp(row.get("trade_time"))
        price = positive_price(row.get("price"))
        if observed and observed <= now and price is not None:
            candidates.append((observed, row, price))
    when, selected, observed_price = max(candidates, key=lambda item: item[0]) if candidates else (None, {}, None)
    fresh = (session_start and when and when >= session_start and selected.get("status") == "PASS"
             and quote_status(observed_price, when, now) == "PASS")
    tag = "LIVE_INTRADAY" if fresh else "DELAYED" if when and market != "CLOSED" else market if when else "UNAVAILABLE"
    price = observed_price if fresh else None

    # TAIFEX may already publish a night row from a finished session. Match
    # the same contract's regular settlement only, independent of that close.
    def matched(rows):
        regular = [r for r in rows if r.get("TradingSession") == "一般"]
        return reference(regular, settlement_day, now.date().isoformat(),
                         {**selected, "price": observed_price}) if when else None

    def archive_reference(rows):
        # Historical archives can repeat an identical exchange row.
        unique = {json.dumps(row, sort_keys=True): row for row in rows}
        found = matched(unique.values())
        return {**found, "source": OPENAPI_SOURCE + " (published snapshot)"} if found else None

    settlement = matched(official) or archive_reference(archived_official)
    implied = (price / settlement["price"] - 1) * 100 if price is not None and settlement else None
    regular = {}
    for row in [*archived_official, *official]:
        month = str(row.get("ContractMonth(Week)", ""))
        raw_day = str(row.get("Date", ""))
        if (row.get("Contract") == "TX" and row.get("TradingSession") == "一般"
                and re.fullmatch(r"[0-9]{8}", raw_day) and raw_day <= settlement_day.replace("-", "")
                and re.fullmatch(r"[0-9]{6}", month) and month >= raw_day[:6]):
            value = positive_price(row.get("SettlementPrice"))
            if value is not None:
                regular[(raw_day, month)] = value
    front_day, front_month = min(regular, key=lambda key: (-int(key[0]), key[1]), default=(None, None))
    return {"freshness": tag, "price": price, "timestamp": when.isoformat() if when else None,
            "source": selected.get("source_path") or selected.get("source"),
            "delivery_month": selected.get("delivery_month"), "settlement": settlement, "implied_return_pct": implied,
            "last_observation": {"price": observed_price, "timestamp": when.isoformat()} if when else None,
            "latest_official_front_settlement": ({"price": regular[(front_day, front_month)],
                                                   "date": datetime.strptime(front_day, "%Y%m%d").date().isoformat(),
                                                   "delivery_month": front_month} if front_month else None),
            "market_status": market, "broker_status": broker.get("status", "UNAVAILABLE")}


def briefing(now, us, us_market, tx, snapshot, revision, issues):
    tw = snapshot["taiwan"]
    state = track(snapshot["scoreboard"], [])
    base = {"status": "PASS", "source_date": tw["date"], "close": tw["close"]}
    bundle = {"target_session_date": tw["date"], "market_context": {"TAIEX": base},
              "readiness": {"sections": {"us_regular_close": {"items": {}}}}, "us_regular_close": {}}
    delayed_inputs = []
    for name in ("SOX", "SP500"):
        item = us[name]
        if item["freshness"] in ("LIVE_INTRADAY", "CLOSED_BAR", "DELAYED") and item["change_pct"] is not None:
            if item["freshness"] == "DELAYED":
                delayed_inputs.append(name)
            bundle["readiness"]["sections"]["us_regular_close"]["items"][name] = "PASS"
            bundle["us_regular_close"][name] = {"change_status": "PASS", "change_pct": item["change_pct"]}
    # The baseline's completed-night gate is reused as an in-memory what-if
    # input. The live quote and report remain explicitly provisional.
    if (tx["implied_return_pct"] is not None and tx["market_status"] == "NIGHT_SESSION"
            and tx["settlement"]["source_date"] == tw["date"]):
        settlement = tx["settlement"]
        bundle["futures"] = {"TXFR1": {"price": tx["price"], "trade_time": tx["timestamp"],
                  "delivery_month": tx["delivery_month"], "source": tx["source"],
                  "settlement_reference": settlement, "status": "COMPLETED_NIGHT_LAST_OBSERVATION", "is_live": False}}
        bundle["readiness"]["sections"]["tx_completed_night"] = {"status": "PASS"}
    opening = forecast(bundle)
    v2 = opening["models"].get("V2-CROSS-BLEND")
    opening["delayed_us_inputs"] = delayed_inputs if v2 else []
    adaptive = None
    if v2 and tw["close"]:
        ret = v2["return_pct"] * state["dynamic_shrink_lambda"]
        delta = tw["close"] * ret / 100
        adaptive = {"return_pct": ret, "delta": delta, "center": tw["close"] + delta}
    research = snapshot["research"]
    hypotheses = [item for item in research.get("hypotheses", [])
                  if item.get("status") == "UNTESTED" and item.get("observed_on") == tw["date"]]
    return {"watermark": WATERMARK, "formal_sample_eligible": False,
            "generated_at_taipei": now.isoformat(timespec="seconds"), "snapshot_revision": revision,
            "market_clock": {"us": us_market, "tx": tx["market_status"], "taiwan_close_date": tw["date"]},
            "us": us, "tx": tx, "taiwan": tw, "opening_what_if": opening,
            "shadow_calibration": state, "shadow_adaptive_preview": adaptive,
            "stocks": {code: {"card": snapshot["cards"].get(code, {}), "close": snapshot["closes"].get(code)}
                       for code in CODES}, "factor_source": snapshot["cards_path"], "research_source": snapshot["research_path"],
            "hypotheses": hypotheses, "issues": issues}


def display(value, suffix="", decimals=2):
    return "N/A" if value is None else f"{value:,.{decimals}f}{suffix}"


def render(data):
    clock, tx, tw, us = (data[k] for k in ("market_clock", "tx", "taiwan", "us"))
    shadow = data["shadow_calibration"]
    lines = ["# 即時市場簡報", "", f"> **{WATERMARK}**", "", f"產生時間（台北）{data['generated_at_taipei']}", "",
             "| 市場 | 狀態 |", "|---|---|", f"| 美股現貨 | {clock['us']} |",
             f"| 台指期 | {clock['tx']} |", f"| 台股現貨前收 | {clock['taiwan_close_date'] or 'N/A'} |",
             "", "## 一、關鍵訊號速覽", ""]
    lines += [f"- SOX {display(us['SOX']['change_pct'], '%')}、台積電 ADR {display(us['TSM_ADR']['change_pct'], '%')}。",
              f"- VIX {display(us['VIX']['price'])}（{us['VIX']['freshness']}）。",
              f"- 台指期與同月日盤結算相比 {display(tx['implied_return_pct'], '%')}（{tx['freshness']}）。"]
    a, b = us["SOX"]["change_pct"], tx["implied_return_pct"]
    if a is not None and b is not None and us["SOX"]["freshness"] == "LIVE_INTRADAY" and a * b < 0:
        lines.append("- SOX 與台指期相對各自參考價的方向相反。")
    lines += ["", "## 二、美股核心與關注清單", "",
              "| 標的 | 最新可用價 | 漲跌幅 | 狀態／台北時戳 | 上一已完成收盤／漲跌 |", "|---|---:|---:|---|---|"]
    for name, row in us.items():
        previous = row.get("completed_reference") or {}
        historical = f"{display(previous.get('price'))}／{display(previous.get('change_pct'), '%')}" if previous else "—"
        lines.append(f"| {name} | {display(row['price'])} | {display(row['change_pct'], '%')} | "
                     f"{row['freshness']}／{row['timestamp'] or 'N/A'} | {historical} |")
    settlement = tx["settlement"] or {}
    front = tx["latest_official_front_settlement"] or {}
    archived_close = next((row["completed_reference"]["timestamp"] for row in us.values()
                           if row.get("completed_reference")), None)
    if archived_close:
        lines += ["", f"上一已完成美股正常盤收盤時戳（台北）{archived_close}。"]
    lines += ["", "## 三、台股開盤 What-If 試算（非正式帳本）", "",
              f"- 上一已完成台股交易日 TAIEX 收盤 {display(tw['close'])}（{tw['date'] or 'N/A'}，{tw['freshness']}）。",
              f"- 台指期 {display(tx['price'])}（{tx['freshness']}）；同月 TAIFEX 日盤結算 {display(settlement.get('price'))}（{settlement.get('source_date') or 'N/A'}）；隱含報酬 {display(tx['implied_return_pct'], '%')}。",
              f"- TAIFEX 近月日盤結算參考 {display(front.get('price'))}（{front.get('date') or 'N/A'}，{front.get('delivery_month') or 'N/A'}）。",
              f"- 影子 lambda {display(shadow['dynamic_shrink_lambda'], decimals=4)}；連續高估旗標 {shadow['regime_flags']['CONSECUTIVE_OVERESTIMATE_BIAS']}，午盤回吐旗標 {shadow['regime_flags']['INTRADAY_FADE_REGIME']}。"]
    last_tx = tx["last_observation"]
    if tx["broker_status"] == "NOT_CONFIGURED" and last_tx:
        lines.append(f"- 台指期延遲快照 {display(last_tx['price'])}（台北 {last_tx['timestamp']}）。")
    lines += ["", "| 模型 | 中心價 | 較台股前收 |", "|---|---:|---:|"]
    models = data["opening_what_if"]["models"]
    delayed = data["opening_what_if"]["delayed_us_inputs"]
    tag = "（盤中延遲試算）" if delayed else ""
    for key in MODEL_NAMES:
        row = models.get(key, {})
        label = key + tag if key in ("V2-CROSS-BLEND", "V3-SHRINK-075") and row else key
        lines.append(f"| {label} | {display(row.get('center'))} | {display(row.get('delta'))} |")
    adaptive = data["shadow_adaptive_preview"] or {}
    lines += [f"| Shadow-Adaptive-Preview{tag} | {display(adaptive.get('center'))} | {display(adaptive.get('delta'))} |",
              "", "## 四、台股九檔位階與籌碼速覽", "",
              "| 代號 | 收盤 | 較 SMA20 | 20 日 RS | 5 日法人淨股數 | 2 ATR 參考價 | 結構 |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for code, row in data["stocks"].items():
        card = row["card"]
        trend = card.get("trend", {})
        lines.append(f"| {code} | {display(row['close'])} | {display(trend.get('close_vs_sma20_pct'), '%')} | "
                     f"{display(card.get('relative_strength', {}).get('rs_vs_0050_20d_pct'))} | "
                     f"{display(card.get('chip_flow', {}).get('inst_net_5d_shares'), decimals=0)} | "
                     f"{display(card.get('volatility_risk', {}).get('stop_ref_2atr'))} | "
                     f"{card.get('setup_regime', 'N/A')}／{trend.get('ma_alignment', 'N/A')} |")
    lines += ["", "### 待驗證研究假設", ""]
    lines.extend(f"- {item.get('code')} {item.get('label')}（{item.get('observed_on')}）" for item in data["hypotheses"])
    if not data["hypotheses"]:
        lines.append("- 目前無同日可用的 UNTESTED 項目。")
    gaps = [f"{name} {row['freshness']}" for name, row in us.items() if row["freshness"] in ("DELAYED", "UNAVAILABLE")]
    inputs = models.get("V2-CROSS-BLEND", {}).get("inputs", {})
    lines += ["", "## 五、資料時效與缺件揭露", "",
              f"- 美股延遲／缺件：{'、'.join(gaps) if gaps else '無'}。Yahoo 盤中延遲值僅作簡報參考。",
              f"- 台指期：{tx['freshness']}，券商來源狀態 {tx['broker_status']}。最近可辨識的觀測時戳 {tx['timestamp'] or 'N/A'}。",
              f"- V2 可用因子：{'、'.join(inputs) if inputs else '無'}。缺項依原模型重新正規化；V1 須有同月台指期報酬。",
              f"- 台股因子來源：{data['factor_source'] or 'N/A'}；研究來源：{data['research_source'] or 'N/A'}。",
              f"- 快照版本：{data['snapshot_revision'] or 'N/A'}。"]
    if delayed:
        lines.append(f"- 盤中延遲試算採用：{'、'.join(delayed)}。")
    lines.extend(f"- {issue}" for issue in data["issues"])
    return "\n".join(lines) + "\n"


# Explicit research candidates are independent of the scheduled nine-stock list.
CANDIDATE_DATASETS = {
    "daily_ohlcv": "TaiwanStockPrice",
    "institutional": "TaiwanStockInstitutionalInvestorsBuySellWide",
    "margin": "TaiwanStockMarginPurchaseShortSale",
}


def candidate_symbols(values):
    codes = tuple(raw.upper() for raw in values)
    if (not 1 <= len(codes) <= 3 or len(set(codes)) != len(codes)
            or any(not re.fullmatch(r"[0-9]{4,6}[A-Z]{0,2}", code) for code in codes)):
        raise ValueError("Specify 1–3 distinct Taiwanese stock/ETF codes")
    return codes


def candidate_filings(values, codes):
    result = {code: [] for code in codes}
    for value in values:
        code, separator, url = value.partition("=")
        code = code.upper()
        parsed = urlsplit(url)
        if (not separator or code not in result or parsed.scheme != "https" or not parsed.hostname
                or parsed.username or parsed.password or any(ch.isspace() for ch in url)):
            raise ValueError("Use --filing CODE=https://... for a requested candidate")
        result[code].append(url)
    return result


def candidate_section_complete(section, kind, minimum):
    rows = section.get("history") or []
    if len(rows) < minimum:
        return False
    if kind == "daily_ohlcv":
        return window_closes(rows, minimum) is not None
    if kind == "institutional":
        return all(flows(row)["total_net_shares"] is not None for row in rows[-minimum:])
    return all(delta(row, "MarginPurchaseTodayBalance", "MarginPurchaseYesterdayBalance") is not None
               for row in rows[-minimum:])


def candidate_requirements(codes):
    required = {code: {"daily_ohlcv": 60, "institutional": 5, "margin": 5} for code in codes}
    required.setdefault("0050", {"daily_ohlcv": 21})
    return required


def candidate_cached_sections(paths, read, now, target, required):
    if not target or not read:
        return {}
    # Bound archive reads: recent raw completed-day inputs, not full historical
    # report/observation replay. A validated complete section avoids that fetch.
    matching = sorted((p for p in paths if re.fullmatch(
        r"\d{4}-\d{2}-\d{2}/(?:observations/(?:evening|morning)/[^/]+|evening|morning)\.json", p)
        and target <= p.split("/")[0] <= now.date().isoformat()), reverse=True)
    primary = [p for p in matching if "/observations/" not in p]
    observations = [p for p in matching if "/observations/" in p]
    cache = {}
    for path in primary[:6] + observations[:6]:
        try:
            data = read(path)
            started = snapshot_clock(data, "fetched_at_taipei")
            received = snapshot_clock(data, "collection_completed_at_taipei")
            if not (started and received and started <= received <= now
                    and snapshot_factor_session(data) == target):
                continue
            relevant = {code: data.get("stocks", {}).get(code, {}) for code in required}
            qualified = qualified_factor_stocks({**data, "stocks": relevant}, target)
        except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError):
            continue
        for code, sections in required.items():
            for kind, minimum in sections.items():
                section = qualified.get(code, {}).get(kind, {})
                if not candidate_section_complete(section, kind, minimum):
                    continue
                item = relevant[code][kind]
                if item.get("dataset") != CANDIDATE_DATASETS[kind]:
                    continue
                key = (code, kind)
                if key not in cache or received > cache[key][0]:
                    evidence = {"source": "FinMind dated archived snapshot", "dataset": item.get("dataset", CANDIDATE_DATASETS[kind]),
                                "source_url": FINMIND_URL, "snapshot_path": path, "status": "QUALIFIED",
                                "source_date": target, "qualified_rows": len(section["history"]),
                                "received_at_taipei": received.isoformat(), "provider_status": item.get("status")}
                    cache[key] = (received, section, evidence)
    return cache


def candidate_fetch_section(code, kind, minimum, target, clock):
    dataset = CANDIDATE_DATASETS[kind]
    start = (datetime.fromisoformat(target).date() - timedelta(days=120 if kind == "daily_ohlcv" else 60)).isoformat()
    requested = clock()
    rows, error = call(finmind, dataset, code, start, target)
    evidence = {"source": "FinMind historical daily", "source_url": FINMIND_URL, "dataset": dataset,
                "query_start": start, "query_end": target, "requested_at_taipei": requested.isoformat(),
                "received_at_taipei": clock().isoformat(), "snapshot_path": None, "status": "FETCH_FAILED",
                "source_date": None, "qualified_rows": 0, "error": error}
    if not isinstance(rows, list):
        return {}, evidence
    # Exclude malformed/wrong-symbol/out-of-window rows. Conflicting duplicates
    # remain visible to the shared strict qualification routine, never merged.
    clean = [row for row in rows if isinstance(row, dict) and row.get("stock_id") == code
             and isinstance(row.get("date"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"])
             and start <= row["date"] <= target]
    evidence["discarded_rows"] = len(rows) - len(clean)
    last = latest(clean)
    evidence["source_date"] = last.get("date") if last else None
    if not last or last["date"] != target:
        evidence["status"] = "MISSING_TARGET_SESSION"
        return {}, evidence
    item = {"status": "PASS", "source_date": target, "data_kind": "daily", "is_live": False,
            "data": last, "history": clean}
    scoped = qualified_factor_stocks({"trade_date_requested": target, "stocks": {code: {kind: item}}}, target)[code][kind]
    evidence["qualified_rows"] = len(scoped.get("history") or [])
    evidence["status"] = "QUALIFIED" if candidate_section_complete(scoped, kind, minimum) else "INCOMPLETE_OR_CONFLICTING_HISTORY"
    return scoped, evidence


def candidate_briefing(now, codes, paths=(), read=None, revision=None, filings=None, clock=None):
    codes = candidate_symbols(codes)
    clock = clock or (lambda: datetime.now(TW))
    filings = filings or {code: [] for code in codes}
    target = completed_session("XTAI", now)["date"]
    required = candidate_requirements(codes)
    cache = candidate_cached_sections(paths, read, now, target, required)
    stocks, evidence = {}, {}
    # One request per missing dataset, plus comparator's daily history only.
    for code, sections in required.items():
        stocks[code], evidence[code] = {}, {}
        for kind, minimum in sections.items():
            key = (code, kind)
            if key in cache:
                _, section, proof = cache[key]
            else:
                section, proof = candidate_fetch_section(code, kind, minimum, target, clock)
            stocks[code][kind], evidence[code][kind] = section, proof
    benchmark = history(stocks["0050"], "daily_ohlcv", target)
    output = {}
    for code in codes:
        stock = stocks[code]
        rows = history(stock, "daily_ohlcv", target)
        card = factor_card(stock, benchmark, target)
        # Reuse the shared window/positive-close logic; compatible with older
        # factor-card schemas as well as the canonical SMA value fields.
        for n in (20, 60):
            values = window_closes(rows, n)
            card["trend"].setdefault(f"sma{n}_twd", mean(values) if values else None)
        daily = metrics(stock, target)
        volume_values = [number(row.get("Trading_Volume")) for row in rows[-20:]]
        avg_volume = mean(volume_values) if (len(volume_values) == 20 and None not in volume_values
                                             and min(volume_values) >= 0) else None
        output[code] = {"close": positive_price(rows[-1].get("close")) if rows else None,
                        "card": card, "liquidity": {"volume_shares": daily["volume_shares"],
                        "turnover_twd": daily["turnover_twd"], "average_volume_20d_shares": avg_volume},
                        "source_evidence": evidence[code],
                        "user_supplied_filing_references": [{"url": url, "status": "USER_REFERENCE_NOT_VERIFIED"}
                                                             for url in filings.get(code, [])]}
    return {"watermark": WATERMARK, "mode": "EXPLICIT_CANDIDATES", "formal_sample_eligible": False,
            "target_session_date": target, "requested_at_taipei": now.isoformat(),
            "generated_at_taipei": clock().isoformat(), "snapshot_revision": revision,
            "requested_codes": list(codes), "stocks": output,
            "benchmark": {"code": "0050", "source_evidence": evidence["0050"]["daily_ohlcv"]}}


def render_candidates(data):
    lines = ["# 自選候選股比較", "", data["watermark"], "",
             f"完成交易日：{data['target_session_date']}；產出：{data['generated_at_taipei']}", "",
             "同一未還原收盤口徑；空值不補造，五日法人為股數，20日相對強弱對照0050。",
             "", "| 代號 | 收盤 | SMA20 | SMA60 | 成交量(股) | 成交金額(TWD) | 20日平均量(股) | 法人5日淨股 | 外資5日淨股 | 20日RS(pp) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for code, stock in data["stocks"].items():
        card, liquidity = stock["card"], stock["liquidity"]
        values = (stock["close"], card["trend"]["sma20_twd"], card["trend"]["sma60_twd"],
                  liquidity["volume_shares"], liquidity["turnover_twd"], liquidity["average_volume_20d_shares"],
                  card["chip_flow"]["inst_net_5d_shares"], card["chip_flow"]["foreign_net_5d_shares"], card["relative_strength"]["rs_vs_0050_20d_pct"])
        lines.append("| " + " | ".join([code, *(display(v) for v in values)]) + " |")
    lines.extend(["", "資料證據（未驗證使用者附註不視為公告事實）："])
    for code, stock in data["stocks"].items():
        for kind, item in stock["source_evidence"].items():
            source = item.get("snapshot_path") or item["source_url"]
            lines.append(f"- {code} {kind}: {item['status']}｜{item.get('source_date')}｜連續日線 {item['qualified_rows']}｜{source}")
        for ref in stock["user_supplied_filing_references"]:
            lines.append(f"- {code} 使用者提供公告參考（未驗證）：{ref['url']}")
    item = data["benchmark"]["source_evidence"]
    lines.append(f"- 0050 比對日線：{item['status']}｜{item.get('source_date')}｜{item['qualified_rows']}日")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-root", type=Path)
    parser.add_argument("--snapshot-ref", default="origin/data/snapshots")
    parser.add_argument("--out", type=Path, default=Path("out/adhoc"))
    parser.add_argument("--candidates", nargs="+", help="1–3 explicit Taiwan stock/ETF codes; candidate-only sandbox")
    parser.add_argument("--filing", action="append", default=[], metavar="CODE=URL",
                        help="Optional user-supplied HTTPS filing reference (not fetched or verified)")
    args = parser.parse_args()
    now = datetime.now(TW)
    if args.filing and not args.candidates:
        parser.error("--filing requires --candidates")
    if args.candidates:
        try:
            codes = candidate_symbols(args.candidates)
            filings = candidate_filings(args.filing, codes)
        except ValueError as exc:
            parser.error(str(exc))
        try:
            paths, read, revision = snapshot_reader(args.snapshot_root, args.snapshot_ref)
        except (OSError, ValueError, subprocess.CalledProcessError):
            paths, read, revision = (), None, None
        result = candidate_briefing(now, codes, paths, read, revision, filings)
        atomic_json(args.out / "candidates-latest.json", result)
        (args.out / "candidates-latest.md").write_text(render_candidates(result), encoding="utf-8")
        print(args.out / "candidates-latest.md")
        return
    tw_day = completed_session("XTAI", now)["date"]
    us_date = completed_session("XNYS", now)["date"]
    us_open = calendar("XNYS").is_open_on_minute(now.replace(second=0, microsecond=0))
    tx_market, start = tx_clock(now, calendar("XTAI").is_session)
    issues = []
    try:
        paths, read, revision = snapshot_reader(args.snapshot_root, args.snapshot_ref)
        snapshot = snapshot_inputs(paths, read, now, tw_day)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        snapshot = snapshot_inputs(set(), None, now, tw_day)
        revision = None
        issues.append(f"快照讀取失敗（{type(exc).__name__}）。")
    with ThreadPoolExecutor(max_workers=3) as pool:
        us_task = pool.submit(collect_us, now, us_open, us_date, snapshot["us_snapshot"], snapshot["us_completed"])
        official_task = pool.submit(call, http_json, TX_URL)
        broker_task = pool.submit(call, collect_quotes, wait_seconds=6, future_snapshot=True, stream=True) if start else None
        us, us_error = us_task.result()
        official, official_error = official_task.result()
        broker, broker_error = broker_task.result() if broker_task else ({}, None)
    for label, error in (("Alpaca IEX", us_error), ("TAIFEX OpenAPI", official_error), ("Shioaji", broker_error)):
        if error:
            issues.append(f"{label} 讀取失敗（{error}）。")
    if not isinstance(official, list):
        official = []
    tx = tx_quote(now, tx_market, start, broker or {}, snapshot["tx_quotes"], official, tw_day, snapshot["tx_rows"])
    result = briefing(now, us, "OPEN" if us_open else "CLOSED", tx, snapshot, revision, issues)
    atomic_json(args.out / "briefing-latest.json", result)
    (args.out / "briefing-latest.md").write_text(render(result), encoding="utf-8")
    print(args.out / "briefing-latest.md")


if __name__ == "__main__":
    main()
