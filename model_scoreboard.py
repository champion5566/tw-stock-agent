"""Lock morning model values and publish separate formal and replay scoreboards."""
import argparse
from datetime import datetime, time
import json
from pathlib import Path
from statistics import mean
import subprocess

from instruments import REPORT_STOCKS
from opening_baseline import settle
from opening_review import group_by_revision, model_revision
from report_handoff import MODELS, TW, git, local_time, original, publication, qualify
from scripts.publish_overlay import timestamp, write_opening_entry
from stock_close_regression import audit_closes, load_official_closes
from teacher_audit import DATED_URL, OFFICIAL_URL, fetch_official, fetch_official_month, official_open

BASELINE = "V0-CARRY"
REPLAY_ALIASES = dict(zip(("V0", "V1", "V2", "V3"),
                         ("V0-CARRY", "V1-TX-ZERO-BASIS", "V2-CROSS-BLEND", "V3-SHRINK-075")))
MORNING_START = time(8, 20)
MORNING_CUTOFF = time(8, 38)


def write_json(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    path.write_text(body, encoding="utf-8")


def centers(forecast, *, require_all=False):
    models = forecast["models"]
    if BASELINE not in models or not set(models) <= MODELS or (require_all and set(models) != MODELS):
        raise ValueError("Missing or unsupported models")
    previous = forecast["previous_close"]
    values = {key: {"center": model["center"]} for key, model in models.items()}
    for model in values.values():
        settle(model["center"], previous, previous)
    return values


def lock_opening(report, day, out):
    generated = timestamp(report.get("generated_at_taipei"))
    run_id = report.get("execution_evidence", {}).get("run_id")
    cutoff = report.get("readiness", {}).get("sections", {}).get("cutoff", {}).get("status")
    if not (report.get("scenario") == "morning" and report.get("execution_kind") == "REPORT"
            and cutoff == "PASS" and run_id and generated):
        return "NOT_QUALIFIED"
    stamp = generated.astimezone(TW)
    if stamp.date().isoformat() != day or not MORNING_START <= stamp.time() <= MORNING_CUTOFF:
        return "NOT_QUALIFIED"
    forecast = report.get("opening_forecast", {})
    try:
        models = centers(forecast, require_all=True)
    except (ValueError, TypeError, KeyError):
        return "MISSING_VALID_FOUR_MODELS"
    try:
        write_opening_entry(out / "ledger/opening" / f"{day}.json", {
            "date": day, "generated_at_taipei": generated.isoformat(),
            "previous_close": forecast["previous_close"], "models": models, "run_id": run_id,
            "model_revision": model_revision(forecast),
        })
    except FileExistsError:
        return "EXISTS"
    return "CREATED"


def preopen(record, day):
    if not record:
        return None
    published = local_time(record["published"])
    entry = json.loads(record["text"])
    generated = local_time(entry["generated_at_taipei"])
    if (entry.get("date") != day or not entry.get("run_id")
            or published.date().isoformat() != day or generated.date() != published.date()
            or not MORNING_START <= generated.time() <= published.time() <= MORNING_CUTOFF):
        return None
    return {**entry, "models": centers(entry, require_all=True), "original_ref": record["ref"]}


def formal_records(ref, as_of):
    by_date = {}
    for path in git("ls-tree", "-r", "--name-only", ref, "--", "ledger/opening", "predictions").splitlines():
        parts = path.split("/")
        if parts[:2] == ["ledger", "opening"] and len(parts) == 3 and path.endswith(".json"):
            day = Path(path).stem
            if day <= as_of:
                try:
                    row = preopen(original(ref, path), day)
                except (ValueError, TypeError, KeyError, subprocess.CalledProcessError):
                    row = None
                if row:
                    by_date[day] = row
        elif len(parts) == 3 and parts[0] == "predictions" and parts[-1] == "morning.md":
            day = parts[1]
            if day <= as_of and day not in by_date:
                row, _ = qualify(ref, day, original(ref, path))
                if row:
                    by_date[day] = row
    return by_date


def metrics(rows):
    windows = {}
    for label, window in (("5", rows[-5:]), ("20", rows[-20:]), ("all", rows)):
        models = {}
        for key in sorted(MODELS):
            pairs = [(row["scores"][key], row["scores"][BASELINE])
                     for row in window if key in row["scores"] and BASELINE in row["scores"]]
            model = {"n": len(pairs), "mae": None, "bias": None,
                     "direction_rate": None, "mae_vs_v0": None}
            if pairs:
                model.update(mae=mean(score["absolute_error"] for score, _ in pairs),
                             bias=mean(score["signed_error"] for score, _ in pairs),
                             direction_rate=mean(score["direction_match"] for score, _ in pairs),
                             mae_vs_v0=mean(score["absolute_error"] - baseline["absolute_error"]
                                            for score, baseline in pairs))
            models[key] = model
        common = [row for row in window if set(row["scores"]) == MODELS]
        best = "INSUFFICIENT_SAMPLE"
        if len(common) >= 20:
            best = min(sorted(MODELS), key=lambda key: mean(row["scores"][key]["absolute_error"] for row in common))
        windows[label] = {"n": len(window), "models": models, "leading_model": best,
                          "leading_model_paired_n": len(common)}
    return {"n": len(rows), "dates": [row["date"] for row in rows], "windows": windows,
            "leading_model": windows["20"]["leading_model"]}


def score(formal, replay, actual_loader, *, as_of=None):
    groups = {}
    for kind, records in (("formal", formal), ("replay", replay)):
        settled, pending = [], []
        seen = set()
        for record in sorted(records, key=lambda row: row["date"]):
            day = record["date"]
            if (as_of is not None and day > as_of) or day in seen:
                continue
            seen.add(day)
            actual = actual_loader(day)
            if not (actual and actual.get("status") == "PASS" and actual.get("source_date") == day
                    and actual.get("source", "").startswith("TWSE MI_5MINS_HIST")):
                pending.append(day)
                continue
            models = centers(record)
            settled.append({"date": day, "actual": actual["open"], "actual_ref": actual["ref"],
                            "original_ref": record["original_ref"],
                            "model_revision": model_revision(record),
                            "scores": {key: settle(model["center"], actual["open"], record["previous_close"])
                                       for key, model in models.items()}})
        versions = {revision: metrics(rows) for revision, rows in group_by_revision(settled).items()}
        latest = settled[-1]["model_revision"] if settled else None
        active = versions[latest] if latest else metrics([])
        groups[kind] = {
            **active, "active_model_revision": latest, "by_model_revision": versions,
            "total_n": len(settled), "pending_dates": pending, "rows": settled,
        }
    return groups


def official_open_loader(errors, handoff):
    # The same pinned handoff run already verified these exact TWSE sessions.
    verified = {}
    replay = handoff.get("opening_settlement_counts", {}).get("replay", {}).get("by_date", {})
    records = [(day, row["actual"], row["actual_ref"]) for day, row in replay.items()]
    records.extend((row["date"], row["actual"], row["actual_ref"])
                   for row in handoff.get("chain", []) if row.get("settlement_status") == "OFFICIAL_SETTLED")
    for day, value, ref in records:
        if ref.split("?", 1)[0].split("#", 1)[0] in {OFFICIAL_URL, DATED_URL.split("?", 1)[0]}:
            verified[day] = {"status": "PASS", "source_date": day, "open": value,
                             "source": "TWSE MI_5MINS_HIST", "ref": ref}
    months = {}
    current = None

    def load(day):
        nonlocal current
        if day in verified:
            return verified[day]
        month = day[:7]
        if month not in months:
            try:
                months[month] = fetch_official_month(day)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                errors[month] = str(exc)
                months[month] = []
        evidence = official_open(day, months[month])
        if evidence:
            evidence["ref"] = DATED_URL.format(month.replace("-", "") + "01")
            return evidence
        if current is None:
            try:
                current = fetch_official()
            except (OSError, ValueError, TypeError, KeyError) as exc:
                errors["current"] = str(exc)
                current = []
        evidence = official_open(day, current)
        if evidence:
            evidence["ref"] = OFFICIAL_URL
        return evidence
    return load


def replay_records(ref, as_of):
    for path in git("ls-tree", "-r", "--name-only", ref, "--", "ledger/replay").splitlines():
        if path.endswith(".json"):
            entry = json.loads(git("show", f"{ref}:{path}"))
            if entry["date"] <= as_of:
                yield {**entry, "original_ref": f"{ref}:{path}",
                       "models": {REPLAY_ALIASES.get(key, key): model for key, model in entry["models"].items()}}


def published(ref, day, slot):
    path = f"reports/{day}/{slot}.json"
    try:
        stamp, bundle = publication(ref, path)
    except (ValueError, subprocess.CalledProcessError):
        exists = git("ls-tree", "--name-only", ref, "--", path)
        return {"status": "INVALID" if exists else "MISSING", "report": path}, {}
    if not isinstance(bundle, dict) or bundle.get("scenario") != slot:
        return {"status": "INVALID", "report": path}, {}
    readiness = bundle.get("readiness", {})
    cutoff = timestamp(readiness.get("cutoff_taipei"))
    actual = local_time(stamp)
    timely = (cutoff and actual.date().isoformat() == day and actual <= cutoff
              and bundle.get("execution_kind") == "REPORT"
              and readiness.get("sections", {}).get("cutoff", {}).get("status") == "PASS")
    return {"status": "PASS" if timely else "NOT_TIMELY", "report": path,
            "published_at_taipei": actual.isoformat()}, bundle


def generate(ref, as_of, handoff, out, now):
    errors = {}
    if handoff["data_revision"] != ref:
        raise ValueError("Handoff and scoreboard must read the same pinned snapshot revision")
    loader = official_open_loader(errors, handoff)
    result = score(formal_records(ref, as_of).values(), replay_records(ref, as_of), loader)
    morning_timing, morning = published(ref, as_of, "morning")
    evening_timing, evening = published(ref, as_of, "evening")
    # Keep calendar dependencies out of the morning lock entry point.
    from teacher_context import recent_links, research, session_state, timing

    session = session_state(as_of)
    morning_timing = timing(morning_timing, as_of, "morning", now, session)
    evening_timing = timing(evening_timing, as_of, "evening", now, session)
    from scripts.mechanical_facts import inspect as inspect_facts
    facts = {"morning": inspect_facts(ref, as_of, "morning", morning_timing, morning),
             "evening": inspect_facts(ref, as_of, "evening", evening_timing, evening)}
    actual = loader(as_of) if session == "SESSION" else {"status": session}
    if session != "SESSION":
        closes = {"status": session, "target_session_date": as_of,
                  "symbols": {code: {"status": session} for code in REPORT_STOCKS}}
    elif evening.get("target_session_date") == as_of:
        closes = audit_closes(evening, lambda day: load_official_closes(day, REPORT_STOCKS), REPORT_STOCKS)
    elif evening_timing["status"] == "NOT_DUE":
        closes = {"status": "NOT_DUE", "target_session_date": as_of,
                  "symbols": {code: {"status": "NOT_DUE"} for code in REPORT_STOCKS}}
    else:
        closes = audit_closes({"target_session_date": as_of},
                              lambda day: load_official_closes(day, REPORT_STOCKS), REPORT_STOCKS)
        closes["status"] = "PENDING"
        closes["reason"] = "Awaiting same-session evening report bundle"
        for row in closes["symbols"].values():
            row.update(status="PENDING", reason=("AWAITING_REPORT_CLOSE"
                       if row["source_date"] == as_of else "AWAITING_OFFICIAL_AND_REPORT_CLOSE"))
    identity = {"date": as_of, "generated_at_taipei": now.isoformat(), "data_revision": ref}
    write_json(out / "ledger/model_scoreboard.json", {**identity, **result,
               "stock_close_regression": closes, "opening_source_errors": errors})
    daily = {**identity, "stock_close_regression": closes, "session_status": session,
             "research": research(result["formal"]),
             "last_five_sessions": recent_links(ref, as_of, now),
             "opening_settlement": actual or {"status": "PENDING"},
             "report_timing": {"morning": morning_timing, "evening": evening_timing},
             "mechanical_facts": facts,
             "repair_queue": handoff["repair_gate"], "checkpoints": handoff["checkpoints"]}
    write_json(out / "evaluations/daily-audit-latest.json", daily)
    return result, daily


def summary(result, daily):
    lines = ["## 模型排行榜", "", "| 樣本 | 模型 | n | MAE | ΔMAE vs V0 |",
             "|---|---|---:|---:|---:|"]
    for kind in ("formal", "replay"):
        window = result[kind]["windows"]["20"]
        revision = result[kind]["active_model_revision"]
        label = f"{kind} ({revision})" if revision else kind
        for key, row in sorted(window["models"].items(),
                               key=lambda pair: (pair[1]["mae"] is None, pair[1]["mae"], pair[0])):
            values = ["—" if row[field] is None else f"{row[field]:.2f}" for field in ("mae", "mae_vs_v0")]
            lines.append(f"| {label} | {key} | {row['n']} | {' | '.join(values)} |")
        lines.append(f"| {label} | **{window['leading_model']}** | {window['leading_model_paired_n']} | — | — |")
    normal = {"PASS", "MARKET_CLOSED", "NOT_DUE"}
    lines += ["", f"交易日狀態：{daily.get('session_status', 'UNKNOWN')}", "", "## 今日異常工單", "", "| 項目 | 狀態或下一步 |", "|---|---|"]
    lines.extend(f"| 收盤 {code} | {row.get('reason') or row['status']} |"
                 for code, row in daily["stock_close_regression"]["symbols"].items() if row["status"] not in normal)
    lines.extend(f"| {slot} | {row['status']} |" for slot, row in daily["report_timing"].items()
                 if row["status"] not in normal)
    lines.extend(f"| {slot} facts | {row['status']} ({row.get('reason', 'verified')}) |"
                 for slot, row in daily.get("mechanical_facts", {}).items()
                 if row["status"] in {"MISSING", "INVALID", "UNVERIFIED"})
    if daily["opening_settlement"]["status"] not in normal:
        lines.append(f"| 官方開盤結算 | {daily['opening_settlement']['status']} |")
    for key, item in daily["checkpoints"].items():
        lines.append(f"| {key} | {item['blocker'] or item['next_step'] or 'Await evidence'} |")
    recent = daily.get("last_five_sessions", {})
    if "timely_originals" in recent:
        lines += ["", "## 近五交易日原稿落檔（非手機送達）", "",
                  f"資料包準時 {recent['timely_packages']}；原稿準時 {recent['timely_originals']}；"
                  f"原稿遲到 {recent['late_originals']}；父鏈驗證 {recent['verified_parent_links']}。"]
        for row in recent["exceptions"]:
            status = row["original_timing"]
            if status == "ON_TIME":
                continue
            offset = row.get("original_offset_seconds")
            detail = f"（{offset:+g} 秒）" if status == "LATE" and offset is not None else ""
            lines.append(f"- {row['date']} {row['slot']}: {status}{detail}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    lock = sub.add_parser("lock")
    lock.add_argument("report", type=Path)
    lock.add_argument("--out", type=Path, default=Path("out"))
    run = sub.add_parser("score")
    run.add_argument("--data-ref", required=True)
    run.add_argument("--handoff", type=Path, required=True)
    run.add_argument("--out", type=Path, default=Path("out"))
    run.add_argument("--as-of")
    args = parser.parse_args()
    if args.command == "lock":
        status = lock_opening(json.loads(args.report.read_text()), args.report.parent.name, args.out)
        print(status)
        # A qualified report missing the required models violates its lock contract.
        # The workflow records this step error but still publishes the data package.
        # NOT_QUALIFIED is expected for preview/late/ineligible inputs; it is not an error.
        if status == "MISSING_VALID_FOUR_MODELS":
            raise SystemExit(2)
    else:
        now = datetime.now(TW)
        ref = git("rev-parse", "--verify", "--end-of-options", args.data_ref + "^{commit}")
        result, daily = generate(ref, args.as_of or now.date().isoformat(),
                                 json.loads(args.handoff.read_text()), args.out, now)
        print(summary(result, daily))


if __name__ == "__main__":
    main()
