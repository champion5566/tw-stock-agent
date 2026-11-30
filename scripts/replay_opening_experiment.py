"""Offline, paired opening replay from a pinned snapshot ref and exchange downloads.

Export TX CSV(s) from TAIFEX futDataDown and MI_5MINS_HIST JSON month(s) from
TWSE. These historical downloads are outcome/input evidence for replay only.
"""
import argparse
import csv
from datetime import time
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from futures_settlement import DOWNLOAD_SOURCE, reference
from opening_baseline import blend, completed_night_price, cross_factors, forecast
from opening_review import review
from report_handoff import git, local_time
from teacher_audit import official_month_rows, official_open

ORIGINAL_WEIGHTS = {"TSM_ADR": .20, "SOX": .15, "NASDAQ": .05, "TOPIX": .05, "KOSPI": .10, "TX": .45}
CSV_FIELDS = {"交易日期": "Date", "契約": "Contract", "到期月份(週別)": "ContractMonth(Week)",
              "收盤價": "Last", "結算價": "SettlementPrice", "交易時段": "TradingSession"}
V0 = "V0-CARRY"
V1 = "V1-SAME-CONTRACT"
ORIGINAL = "V2-ORIGINAL"
SETTLEMENT = "V2-SETTLEMENT-ONLY"
CANDIDATE = "V2-CANDIDATE"


def load_tx(paths):
    rows = set()
    columns = tuple(CSV_FIELDS.values())
    for path in paths:
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp950")
        reader = csv.DictReader(text.splitlines())
        if not CSV_FIELDS.keys() <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: unexpected TAIFEX CSV header")
        for row in reader:
            values = {field: (row[name] or "").strip() for name, field in CSV_FIELDS.items()}
            if values["Contract"] == "TX":
                values["Date"] = values["Date"].replace("/", "")
                rows.add(tuple(values[column] for column in columns))
    return [dict(zip(columns, row)) for row in sorted(rows)]


def score_day(report, day, rows, actual):
    if (report.get("scenario") != "morning" or report.get("execution_kind") != "REPORT"
            or report.get("readiness", {}).get("sections", {}).get("cutoff", {}).get("status") != "PASS"):
        return None, "REPORT_CUTOFF_NOT_PASS"
    generated = local_time(report["generated_at_taipei"])
    if generated.date().isoformat() != day or not time(8, 20) <= generated.time() <= time(8, 38):
        return None, "REPORT_GENERATION_OUTSIDE_WINDOW"
    if not actual:
        return None, "OFFICIAL_OPEN_MISSING"
    price = completed_night_price(report)
    if price is None:
        return None, "COMPLETED_NIGHT_MISSING"
    tx = report["futures"]["TXFR1"]
    tx["settlement_reference"] = reference(rows, report.get("target_session_date"), day, tx, source=DOWNLOAD_SOURCE)
    candidate = forecast(report)
    models = candidate["models"]
    v1 = models.get("V1-TX-ZERO-BASIS")
    v2 = models.get("V2-CROSS-BLEND")
    if not v1:
        return None, "SAME_CONTRACT_SETTLEMENT_OR_CASH_CLOSE_MISSING"
    if not v2 or set(v2["inputs"]) != {"TX", "SOX", "SP500", "TOPIX", "KOSPI"}:
        return None, "EXACT_CANDIDATE_WEIGHTS_NEED_ALL_FIVE_FACTORS"
    close = candidate["previous_close"]
    signals = cross_factors(report, ORIGINAL_WEIGHTS)
    original = blend(close, {**signals, "TX": (price / close - 1) * 100}, ORIGINAL_WEIGHTS)
    settlement = blend(close, {**signals, "TX": v1["return_pct"]}, ORIGINAL_WEIGHTS)
    if not original or not settlement:
        return None, "INVALID_BLEND"
    record = {
        "date": day, "eligible": True, "actual": actual["open"],
        "previous_close": close, "models": {V0: models[V0], V1: v1,
            ORIGINAL: original, SETTLEMENT: settlement, CANDIDATE: v2},
    }
    return record, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--tx", nargs="+", type=Path, required=True)
    parser.add_argument("--twse", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    ref = git("rev-parse", args.ref).strip()
    rows = load_tx(args.tx)
    actuals = []
    for path in args.twse:
        payload = json.loads(path.read_bytes())
        actuals.append((path, official_month_rows(payload)))

    records, excluded = [], {}
    for path in git("ls-tree", "-r", "--name-only", ref, "--", "reports").splitlines():
        if not path.endswith("/morning.json"):
            continue
        day = path.split("/")[1]
        report = json.loads(git("show", f"{ref}:{path}"))
        actual = None
        for file, raw in actuals:
            actual = official_open(day, raw)
            if actual:
                break
        entry, reason = score_day(report, day, rows, actual)
        if entry is None:
            excluded[day] = reason
            continue
        records.append({**entry, "original_ref": f"{ref}:{path}", "actual_ref": file.name})
    print(json.dumps({
        "snapshot_revision": ref, "formal_sample_eligible": False,
        "sources": {"futures": [p.name for p in args.tx], "twse": [p.name for p in args.twse]},
        "excluded": excluded, **review(records),
        "inputs": {record["date"]: {
            "settlement": record["models"][V1]["settlement_reference"],
            "centers": {key: model["center"] for key, model in record["models"].items()},
            "actual": record["actual"],
        } for record in records},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
