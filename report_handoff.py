"""Audit the original report chain at one data-branch revision."""
import argparse
from datetime import datetime, time
import json
import os
from math import isfinite
from pathlib import Path
import re
import subprocess
from zoneinfo import ZoneInfo

from opening_review import review
from execution_supervisor import stop_gate
from paper_actions import evaluate, summarize
from teacher_audit import DATED_URL, fetch_official_month, official_open

TW = ZoneInfo("Asia/Taipei")
MODELS = {"V0-CARRY", "V1-TX-ZERO-BASIS", "V2-CROSS-BLEND", "V3-SHRINK-075"}


def git(*args):
    return subprocess.check_output(["git", *args], text=True, stderr=subprocess.DEVNULL).strip()


def original(ref, path):
    history = git("log", "--first-parent", "--format=%H %cI", "--diff-filter=A", ref, "--", path)
    if not history:
        return None
    commit, timestamp = history.splitlines()[-1].split(" ", 1)
    return {"ref": f"{commit}:{path}", "published": timestamp, "text": git("show", f"{commit}:{path}")}


def block(text, name):
    match = re.search(r"(?m)^\[" + re.escape(name) + r"\]\s*$", text)
    if not match:
        return ""
    return re.split(r"(?m)^\[[A-Z_]+\]\s*$", text[match.end():], maxsplit=1)[0].strip()


def prediction(text):
    section = block(text, "PREDICTION_LEDGER")
    start = section.find("{")
    if start < 0:
        raise ValueError("Forecast JSON missing")
    return json.JSONDecoder().raw_decode(section[start:])[0]


def local_time(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("Missing timezone")
    return stamp.astimezone(TW)


def publication(ref, path):
    # The bundle can change later. Read the exact file-changing commit reachable
    # from the forecast's source revision, never the latest branch file.
    value = git("log", "-1", "--first-parent", "--format=%H %cI", ref, "--", path)
    if not value:
        raise ValueError("No source publication")
    commit, timestamp = value.split(" ", 1)
    return timestamp, json.loads(git("show", f"{commit}:{path}"))


def qualify(ref, day, record):
    if not record:
        return None, "MISSING_ORIGINAL"
    try:
        published = local_time(record["published"])
        if published.date().isoformat() != day or not time(8, 20) <= published.time() < time(9):
            return None, "OUTSIDE_PREOPEN_WINDOW"
        text = record["text"]
        if f"OPEN-{day.replace('-', '')}-AM" not in text:
            return None, "IDENTITY_MISMATCH"
        match = re.search(r"(?i)source ref[ :]+([0-9a-f]{40})", text)
        if not match or subprocess.run(
            ["git", "merge-base", "--is-ancestor", match[1], ref], capture_output=True
        ).returncode:
            return None, "UNVERIFIED_SOURCE_REF"
        timestamp, source = publication(match[1], f"reports/{day}/morning.json")
        source_published = local_time(timestamp)
        if published < source_published:
            return None, "ORIGINAL_BEFORE_SOURCE_PUBLICATION"
        clocks = [local_time(source["generated_at_taipei"]), source_published]
        fetched = source["source_fetched_at"]
        clocks.extend(local_time(fetched[key]) for key in ("market", "cross"))
        if any(stamp.date().isoformat() != day or not time(8, 20) <= stamp.time() <= time(8, 38)
               for stamp in clocks):
            return None, "SOURCE_OUTSIDE_CUTOFF"
        if (source.get("execution_kind") != "REPORT" or source.get("scenario") != "morning"
                or source.get("readiness", {}).get("sections", {}).get("cutoff", {}).get("status") != "PASS"):
            return None, "UNQUALIFIED_SOURCE"
        data = prediction(text)
        if data != source.get("opening_forecast"):
            return None, "MODEL_PAYLOAD_MISMATCH"
        if "V0-CARRY" not in data["models"] or not set(data["models"]) <= MODELS:
            return None, "UNSUPPORTED_MODELS"
        numbers = [data["previous_close"], *(model["center"] for model in data["models"].values())]
        if any(type(value) not in (int, float) or not isfinite(value) or value <= 0 for value in numbers):
            return None, "INVALID_MODEL_VALUES"
        return {"date": day, "original_ref": record["ref"], "published_at": record["published"],
                "source_ref": match[1], "models": data["models"],
                "previous_close": data["previous_close"],
                **({"forecast_version": data["forecast_version"]} if "forecast_version" in data else {})}, "VERIFIED_PREOPEN_ORIGINAL"
    except (AttributeError, KeyError, TypeError, ValueError, subprocess.CalledProcessError):
        return None, "INVALID_OR_UNAVAILABLE_EVIDENCE"


def session_file(paths, before, slot):
    return next((path for path in reversed(paths)
                 if path.endswith(f"/{slot}.md") and path.split("/")[1] < before), None)


def report_chain(ref, day, paths, actual_loader):
    current = original(ref, f"predictions/{day}/morning.md")
    forecast, status = qualify(ref, day, current)
    expected = None
    try:
        _, morning = publication(forecast["source_ref"] if forecast else ref, f"reports/{day}/morning.json")
        row = morning.get("market_context", {}).get("TAIEX", {})
        if row.get("status") == "PASS" and row.get("source_date", day) < day:
            expected = row["source_date"]
    except (KeyError, TypeError, ValueError, subprocess.CalledProcessError):
        pass
    evening_path = f"predictions/{expected}/evening.md" if expected else session_file(paths, day, "evening")
    parent = original(ref, evening_path) if evening_path else None
    result = {
        "date": day, "morning_ref": current["ref"] if current else None,
        "opening_status": status,
        "expected_previous_session": expected,
        "previous_evening_ref": parent["ref"] if parent else None,
        "previous_evening_state": "AVAILABLE" if parent and block(parent["text"], "RESEARCH_STATE") else "MISSING",
        "same_day_evening_ref": None,
        "next_morning_ref": None,
        "next_morning_handoff": "PENDING",
    }
    evening = original(ref, f"predictions/{day}/evening.md")
    if evening:
        result["same_day_evening_ref"] = evening["ref"]
        following = next((p for p in paths if p.endswith("/morning.md") and p.split("/")[1] > day), None)
        next_morning = original(ref, following) if following else None
        if next_morning:
            state = block(next_morning["text"], "RESEARCH_STATE")
            result["next_morning_ref"] = next_morning["ref"]
            result["next_morning_handoff"] = "VERIFIED" if evening["ref"] in state else "PARENT_REF_MISSING"
    if forecast:
        result.update(forecast)
        try:
            actual = actual_loader(day)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            result["settlement_status"] = "OFFICIAL_SOURCE_UNAVAILABLE"
            result["actual_error"] = type(exc).__name__
        else:
            if actual:
                result.update(actual=actual["open"], actual_ref=actual["ref"], eligible=True,
                              settlement_status="OFFICIAL_SETTLED")
            else:
                result["settlement_status"] = "OFFICIAL_SESSION_UNAVAILABLE"
    return result


def paper_review(ref, paths, as_of):
    quotes = {}
    rows = []
    seen = set()

    def quote(symbol, day):
        if day not in quotes:
            path = f"reports/{day}/evening.json"
            try:
                _, bundle = publication(ref, path)
                quotes[day] = bundle
            except (ValueError, subprocess.CalledProcessError):
                quotes[day] = {}
        bundle = quotes[day]
        item = bundle.get("stocks", {}).get(symbol, {}).get("daily_ohlcv", {})
        if item.get("status") != "PASS" or item.get("source_date") != day:
            return None
        values = item.get("data") or {}
        return {"open": values.get("open"), "high": values.get("max"), "low": values.get("min"),
                "volume": values.get("Trading_Volume"), "ref": f"{ref}:reports/{day}/evening.json"}

    try:
        supported = set(git("grep", "-l", "-e", r"^\[ACT\][[:space:]]*$", ref, "--", "predictions").splitlines())
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 1:
            raise
        supported = set()
    for path in paths:
        if f"{ref}:{path}" not in supported:
            continue
        if not path.endswith(("/morning.md", "/evening.md")) or path.split("/")[1] > as_of:
            continue
        record = original(ref, path)
        if not record:
            continue
        for section in re.finditer(r"(?ms)^\[ACT\][ \t]*\n(.*?)(?=^\[[A-Z_]+\][ \t]*$|\Z)", record["text"]):
            raw = section[1].strip()
            if raw.startswith("```json"):
                raw = raw.removeprefix("```json").removesuffix("```").strip()
            try:
                action = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(action, dict) or not isinstance(action.get("id"), str):
                continue
            if action["id"] in seen:
                continue
            seen.add(action["id"])
            row = evaluate(action, local_time(record["published"]), quote, as_of)
            rows.append({**row, "original_ref": record["ref"]})
    return {"rows": rows, "metrics": summarize(rows)}


def document_status(paths, required):
    return {path: "PRESENT_AT_PINNED_COMMIT" if path in paths else "MISSING_AT_PINNED_COMMIT"
            for path in required}


def evening_status(ref, day, observed):
    report_path = f"reports/{day}/evening.json"
    ledger_path = f"predictions/{day}/evening.md"
    status = {"date": day, "report_path": report_path, "ledger_path": ledger_path}
    try:
        tracked = set(git("ls-tree", "-r", "--name-only", ref, "--", report_path, ledger_path).splitlines())
        status["tracked"] = sorted(tracked)
        status["original_ref"] = None
        status["timely_bundle"] = False
        if ledger_path in tracked:
            record = original(ref, ledger_path)
            if not record:
                raise ValueError("Original ledger commit could not be read")
            status["original_ref"] = record["ref"]
            status["ledger_published_at"] = record["published"]
        if report_path in tracked:
            timestamp, bundle = publication(ref, report_path)
            committed = local_time(timestamp)
            generated = local_time(bundle["generated_at_taipei"])
            status["bundle_published_at"] = timestamp
            status["timely_bundle"] = (
                bundle.get("scenario") == "evening" and bundle.get("execution_kind") == "REPORT"
                and generated.date().isoformat() == day and committed.date().isoformat() == day
                and time(22, 50) <= generated.time() <= committed.time() <= time(22, 58)
                and bundle.get("readiness", {}).get("sections", {}).get("cutoff", {}).get("status") == "PASS"
            )
    except (KeyError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        return {**status, "status": "LOOKUP_FAILED", "error": type(exc).__name__,
                "retry": "Fetch the data branch and repeat the exact revision/tree and original file lookup."}
    missing = []
    if not status["timely_bundle"]:
        missing.append("TIMELY_BUNDLE_MISSING")
    if not status["original_ref"]:
        missing.append("EVENING_ORIGINAL_MISSING")
    status["missing"] = missing
    if not missing:
        return {**status, "status": "PUBLISHED", "retry": None}
    due = datetime.combine(datetime.fromisoformat(day).date(), time(23), TW)
    if observed < due:
        return {**status, "status": "NOT_DUE", "retry": f"After {due.isoformat()}, repin the branch and inspect scheduled execution and both paths."}
    return {**status, "status": "MISSING_AFTER_DEADLINE",
            "retry": "Inspect the actual preparation and evening producer runs; retry only after the missing stage has evidence. Preserve original timestamps."}


def correction_handoffs(ref, day, paths):
    prefix = f"ledger/corrections/{day}-"
    files = git("ls-tree", "-r", "--name-only", ref, "--", "ledger/corrections").splitlines()
    correction_refs = []
    for path in files:
        if not path.startswith(prefix) or not path.endswith(".json"):
            continue
        record = original(ref, path)
        if record:
            body = json.loads(record["text"])
            if body.get("date") == day and body.get("original_ref") and body.get("id"):
                correction_refs.append({"id": body["id"], "ref": record["ref"], "morning_ref": body["original_ref"]})
    evening = original(ref, f"predictions/{day}/evening.md")
    following = next((p for p in paths if p.endswith("/morning.md") and p.split("/")[1] > day), None)
    next_morning = original(ref, following) if following and evening else None
    links = {"date": day, "corrections": correction_refs,
             "evening_ref": evening["ref"] if evening else None,
             "next_morning_ref": next_morning["ref"] if next_morning else None}
    if not correction_refs:
        return {**links, "status": "WAIT_CORRECTION", "retry": "Read back a dated correction linked to the morning original."}
    morning = original(ref, f"predictions/{day}/morning.md")
    if not morning or any(c["morning_ref"] != morning["ref"] for c in correction_refs):
        return {**links, "status": "CORRECTION_MORNING_REF_MISMATCH", "retry": "Check the correction against the immutable morning original."}
    if not evening:
        return {**links, "status": "WAIT_EVENING", "retry": "After the scheduled evening, read the original and verify both refs."}
    if any(c["ref"] not in evening["text"] for c in correction_refs):
        return {**links, "status": "EVENING_CORRECTION_REF_MISSING", "retry": "Verify the correction readback and an additive evening acknowledgement; preserve the original."}
    if not next_morning:
        return {**links, "status": "WAIT_NEXT_MORNING", "retry": "Read the next eligible trading day's original after the scheduled morning."}
    parent_state = block(next_morning["text"], "RESEARCH_STATE")
    if evening["ref"] not in parent_state:
        return {**links, "status": "NEXT_MORNING_REF_MISSING", "retry": "Check the next morning's actual RESEARCH_STATE and retain the missing reference as a repair."}
    return {**links, "status": "VERIFIED", "retry": None}


def settlement_summary(formal, replay_rows):
    """Count unique official replay sessions separately from formal observations."""
    formal_dates = sorted({row["date"] for row in formal["rows"]})
    replay = {}
    for row in sorted(replay_rows or (), key=lambda row: (
        row["date"], row.get("record") != f'ledger/replay/{row["date"]}.json',
        row.get("record", ""),
    )):
        evidence = row.get("actual_evidence", {})
        if (row.get("scores") and row.get("actual_ref") and evidence.get("status") == "PASS"
                and evidence.get("source_date") == row["date"]
                and evidence.get("source", "").startswith("TWSE MI_5MINS_HIST")):
            replay.setdefault(row["date"], {
                "record": row.get("record"), "actual_ref": row["actual_ref"], "actual": row["actual"],
                "scores": row["scores"],
            })
    return {
        "formal": {"n": len(formal_dates), "dates": formal_dates},
        "replay": {"n": len(replay) if replay_rows is not None else None, "dates": sorted(replay), "by_date": replay},
    }


def audit(ref, as_of, observed=None, missing_probe_status=None, replay_rows=None, stock_close_evidence=None):
    observed = observed or datetime.now(TW)

    paths = sorted(path for path in git("ls-tree", "-r", "--name-only", ref, "--", "predictions").splitlines()
                   if re.fullmatch(r"predictions/\d{4}-\d{2}-\d{2}/(morning|evening)\.md", path))
    days = sorted({p.split("/")[1] for p in paths if re.fullmatch(
        r"predictions/\d{4}-\d{2}-\d{2}/morning\.md", p) and p.split("/")[1] <= as_of})[-20:]
    days = sorted({*days, as_of})
    months = {}

    def actual(day):
        month = day[:7]
        if month not in months:
            try:
                months[month] = fetch_official_month(day)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                months[month] = exc
        if isinstance(months[month], Exception):
            raise months[month]
        row = official_open(day, months[month])
        if row:
            row["ref"] = DATED_URL.format(month.replace("-", "") + "01") + "#session=" + day
        return row

    chain = [report_chain(ref, day, paths, actual) for day in days]
    latest = chain[-1]
    try:
        _, morning = publication(latest.get("source_ref", ref), f"reports/{as_of}/morning.json")
        breadth = morning.get("market_context", {}).get("breadth", {})
    except (ValueError, subprocess.CalledProcessError):
        breadth = {}
    corrections = []
    if breadth.get("status") == "PASS" and breadth.get("declines", 0) > 0:
        corrections.append({
            "id": f"BREADTH-{as_of}", "scope": "prior-session TWSE stocks",
            "source": breadth,
            "rule": "Describe breadth with counts. Broad advance does not establish limit-up breadth or a confirmed reversal.",
        })

    code = git("rev-parse", "HEAD")
    tree = set(git("ls-tree", "-r", "--name-only", code).splitlines())
    required = ("docs/REPORT_CONTRACT.md", "docs/OPERATIONS.md", "docs/PROVIDER_POLICY.md",
                "docs/REVIEW_AGENT.md", "docs/REPORT_PLAYBOOK.md")
    documents = document_status(tree, required)
    raw_queue = git("show", f"{code}:docs/repair_queue.json")
    queue = json.loads(raw_queue)
    attempts = []
    gate = stop_gate(queue, attempts)
    gate_before = gate
    formal = review(chain)
    settlement = settlement_summary(formal, replay_rows)
    publication_check = evening_status(ref, as_of, observed)
    incident = evening_status(ref, "2026-11-16", observed)
    linked_days = sorted({as_of, *(path.split("/")[-1][:10] for path in git("ls-tree", "-r", "--name-only", ref, "--", "ledger/corrections").splitlines() if re.match(r"ledger/corrections/\d{4}-\d{2}-\d{2}-", path))})
    handoffs = []
    for day in linked_days:
        try:
            handoffs.append(correction_handoffs(ref, day, paths))
        except (ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
            handoffs.append({"date": day, "status": "LOOKUP_FAILED", "error": type(exc).__name__,
                             "retry": "Re-read the pinned tree, correction JSON and original ledgers."})
    # Each entry gets an actual evidence lookup. Retain continuation for items
    # that still require a patch or independent report-consumer verification.
    for pending in gate["unattempted_or_incomplete"]:
        issue = pending["id"]
        outcome = "CHECKED"
        evidence = {
            "opening-directional-model": latest["opening_status"],
            "opening-producer": latest["morning_ref"],
            "opening-settlement": latest.get("settlement_status"),
            "extreme-event-research": [record["id"] for record in corrections],
            "stock-close-regression": "reports",
            "nikkei-fresh-fallback": "cross_market",
            "evening-publication-gap": {"current": publication_check, "incident_2026_11_16": incident},
        }.get(issue)
        if issue == "stock-close-regression" and stock_close_evidence:
            evidence = stock_close_evidence
        if evidence in ("reports", "cross_market"):
            try:
                _, bundle = publication(ref, f"reports/{as_of}/morning.json")
                sections = bundle.get("readiness", {}).get("sections", {})
                evidence = sections.get("asia_open" if issue == "nikkei-fresh-fallback" else "required_stock_data")
            except (ValueError, subprocess.CalledProcessError):
                evidence = None
        if issue == "opening-directional-model":
            score = next((row for row in formal["rows"] if row["date"] == as_of), None)
            evidence = {
                "opening_status": latest["opening_status"],
                "original_ref": latest.get("original_ref"),
                "source_ref": latest.get("source_ref"),
                "published_at": latest.get("published_at"),
                "actual_ref": latest.get("actual_ref"),
                "scores": score["scores"] if score else {},
            }
            missing = []
            if latest["opening_status"] != "VERIFIED_PREOPEN_ORIGINAL":
                missing.append("qualified pre-open original")
            if set(latest.get("models", {})) != MODELS:
                missing.append("all four original models")
            if latest.get("settlement_status") != "OFFICIAL_SETTLED" or set(evidence["scores"]) != MODELS:
                missing.append("same-session official paired settlement")
            evidence["remaining_acceptance"] = missing
            outcome = "ACCEPTANCE_MET" if not missing else "ACCEPTANCE_PENDING"
        if issue == "opening-settlement":
            evidence = settlement
            baseline_replay = settlement["replay"]["by_date"].get("2026-11-24", {})
            formal_case = next((row for row in formal["rows"] if row["date"] == "2026-11-25"), {})
            missing = []
            if not baseline_replay or set(baseline_replay["scores"]) != MODELS:
                missing.append("11/24 same-session official replay scores")
            if "2026-11-24" in settlement["formal"]["dates"]:
                missing.append("11/24 replay excluded from formal metrics")
            if set(formal_case.get("scores", {})) != MODELS:
                missing.append("11/25 official formal scores")
            dedup_verified = replay_rows is not None and settlement_summary(formal, [*replay_rows, *replay_rows]) == settlement
            if not dedup_verified:
                missing.append("duplicate replay input did not reproduce identical evidence")
            outcome = "ACCEPTANCE_PENDING" if missing else "ACCEPTANCE_MET"
            evidence = {**settlement, "dedup_verified": dedup_verified, "remaining_acceptance": missing}
        if issue == "evening-publication-gap":
            outcome = incident["status"]
        attempts.append({"id": issue, "action": pending["next"], "outcome": outcome,
                         "evidence": evidence, "data_revision": ref})
    gate = stop_gate(queue, attempts)
    by_id = {attempt["id"]: attempt for attempt in attempts}
    checkpoints = {}
    for item in queue:
        if item["stage"] == "VERIFIED":
            continue
        attempt = by_id.get(item["id"], {})
        saved = item.get("checkpoint") or {}
        checkpoints[item["id"]] = {
            "updated_at": observed.isoformat(),
            "last_action": attempt.get("action", saved.get("last_action")),
            "blocker": item.get("blocked") or saved.get("blocker"),
            "next_step": attempt.get("action", saved.get("next_step")),
            "evidence": attempt.get("evidence", item.get("evidence", {}).get("BLOCKED")),
        }
    probe = None
    if missing_probe_status is not None:
        missing_path = "docs/__teacher_acceptance_nonexistent__.md"
        probe = {"path": missing_path, "http_status": missing_probe_status,
                 "tree_status": document_status(tree, [missing_path])[missing_path],
                 "subsequent_work": [attempt["id"] for attempt in attempts]}
    return {"data_revision": ref, "code_revision": code, "as_of_taipei": as_of,
            "chain": chain, "formal_opening": formal, "corrections": corrections,
            "opening_settlement_counts": settlement,
            "paper_research": paper_review(ref, paths, as_of),
            "documentation": documents, "missing_document_probe": probe,
            "evening_publication": publication_check, "correction_handoffs": handoffs,
            "attempts": attempts, "checkpoints": checkpoints, "repair_gate_before": gate_before, "repair_gate": gate}


def repair_summary(result):
    gate = result["repair_gate"]
    next_item = gate["next"]
    lines = ["## Codex repair handoff", "",
             f"Next: {next_item['id']} — {next_item['next']}" if next_item else f"Queue: {gate['status']}", ""]
    for issue, checkpoint in result["checkpoints"].items():
        evidence = json.dumps(checkpoint["evidence"], ensure_ascii=False).replace("`", "'")
        if len(evidence) > 400:
            evidence = evidence[:400] + "… (full evidence in report-handoff JSON)"
        step = checkpoint["next_step"] or "Await evidence"
        if issue in gate["waiting"]:
            step = "Waiting — " + step
        blocker = f" — {checkpoint['blocker']}" if checkpoint["blocker"] else ""
        lines.append(f"- **{issue}** — {step}{blocker}. Evidence: `{evidence}`")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-ref", required=True)
    parser.add_argument("--as-of", default=datetime.now(TW).date().isoformat())
    parser.add_argument("--output", required=True)
    parser.add_argument("--missing-probe-status", type=int)
    parser.add_argument("--replay-evidence", type=Path)
    args = parser.parse_args()
    ref = git("rev-parse", "--verify", "--end-of-options", args.data_ref + "^{commit}")
    teacher = json.loads(args.replay_evidence.read_text()) if args.replay_evidence else {}
    result = audit(ref, args.as_of, missing_probe_status=args.missing_probe_status,
                   replay_rows=teacher.get("replays"),
                   stock_close_evidence=teacher.get("stock_close_regression"))
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(json.dumps({key: result[key] for key in ("repair_gate_before", "attempts", "repair_gate",
                                                   "missing_document_probe", "correction_handoffs", "opening_settlement_counts")},
                     ensure_ascii=False))
    summary = repair_summary(result)
    print(summary)
    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(summary_path).open("a", encoding="utf-8") as stream:
            stream.write(summary)


if __name__ == "__main__":
    main()
