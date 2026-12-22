"""Read-only #13 evidence. Run python ledger_window_audit.py 2026-12-14 > /tmp/DAILY_HEALTH.json."""
import argparse
import json
import re
import subprocess
from datetime import date, datetime, time

from quote_quality import TW
from report_contract import CUTOFF_TIMES, DELIVERY_TIMES, US_REQUIRED, cutoff_age_status
from report_handoff import git, block
from session_calendar import calendar


def sessions(start):
    cal = calendar("XTAI")
    day = cal.date_to_session(start, direction="next")
    return [cal.session_offset(day, i).date().isoformat() for i in range(-1, 5)]


def state(text):
    part = block(text, "RESEARCH_STATE")
    obj, _ = json.JSONDecoder().raw_decode(part[part.index("{"):])
    if not isinstance(obj, dict) or not obj.get("report_id"):
        raise ValueError("missing state ID")
    return obj


def read_original(ref, path):
    history = git("log", "--first-parent", "--format=%H %cI", ref, "--", path).splitlines()
    if len(history) != 1:
        raise ValueError("MISSING" if not history else "MULTIPLE_REVISIONS")
    sha, stamp = history[0].split()
    blob = git("rev-parse", ref + ":" + path)
    try:
        record = state(git("show", blob))
    except ValueError:
        raise ValueError("NO_STRUCTURED_STATE") from None
    return sha, datetime.fromisoformat(stamp).astimezone(TW), blob, record


def verify_link(child, parent, parent_path):
    commit, stamp, _, record = child
    _, previous, blob, original = parent
    if not previous < stamp or record.get("parent_report_id") != original["report_id"]:
        return "PARENT_ID_OR_ORDER"
    sha, _, path = str(record.get("parent_ref")).partition(":")
    if not re.fullmatch("[0-9a-f]{40}", sha) or path != parent_path:
        return "PARENT_REF_MISSING_OR_WRONG"
    git("merge-base", "--is-ancestor", sha, commit + "^1")
    return "VERIFIED" if git("rev-parse", sha + ":" + path) == blob else "PARENT_BLOB_MISMATCH"


def original_timing(stamp, slot, deadline):
    """Original Git publication evidence only; never a phone delivery receipt."""
    local = stamp.astimezone(TW)
    opening = {"morning": time(8, 20), "evening": time(22, 50)}[slot]
    if (local.date() != deadline.date() or local.time() < opening
            or (slot == "morning" and local.time() >= time(9))):
        return "OUT_OF_SESSION"
    return "ON_TIME" if local <= deadline else "LATE"


def inspect(ref, day, slot, parent_path, now):
    deadline = datetime.combine(date.fromisoformat(day), DELIVERY_TIMES[slot], TW)
    row = dict(date=day, slot=slot, parent_path=parent_path, delivery_ack="UNKNOWN")
    if now < deadline:
        return dict(row, chain="PENDING", package="PENDING", original_timing="PENDING")
    row["original_timing"] = "UNVERIFIABLE"
    stage = "CHILD"
    try:
        child = read_original(ref, f"predictions/{day}/{slot}.md")
        row.update(original_sha=child[0], original_blob=child[2], published=child[1].isoformat(),
                   original_timing=original_timing(child[1], slot, deadline),
                   original_offset_seconds=(child[1] - deadline).total_seconds())
        stage = "PARENT"
        parent = read_original(ref, parent_path)
        row.update(parent_blob=parent[2], parent_ref=child[3].get("parent_ref"))
        stage = "LINK"
        row["chain"] = verify_link(child, parent, parent_path)
        if child[1].date().isoformat() != day or (slot == "morning" and child[1].hour >= 9):
            row["chain"] = "OUT_OF_SESSION"
    except (ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        if stage == "CHILD" and isinstance(exc, ValueError) and str(exc) == "MISSING":
            row["original_timing"] = "MISSING"
        row["reason"] = stage + "_" + (str(exc) if isinstance(exc, ValueError) else type(exc).__name__)
        row["chain"] = "UNVERIFIABLE"
    try:
        path = f"reports/{day}/{slot}.json"
        data = json.loads(git("show", ref + ":" + path))
        sha, stamp = git("log", "-1", "--format=%H %cI", ref, "--", path).split()
        published = datetime.fromisoformat(stamp).astimezone(TW)
        cutoff = datetime.combine(deadline.date(), CUTOFF_TIMES[slot], TW)
        generated = datetime.fromisoformat(data["generated_at_taipei"])
        valid = (data["execution_kind"] == "REPORT" and data["scenario"] == slot
                 and data["timing_eligible_at_publish_check"] is True
                 and generated.astimezone(TW).date() == deadline.date()
                 and generated <= published <= cutoff)
        row.update(package="ON_TIME" if valid else "INVALID_OR_LATE", report_sha=sha,
                   readiness=data["readiness"]["data_readiness"], run_id=data["execution_evidence"]["run_id"])
        if slot == "evening":
            check = max(deadline, datetime.fromisoformat(row.get("published", deadline.isoformat())))
            us = data["cross_market"]["us"]
            tx = data["futures"].get("TXFR1", {})
            row["age_check_at"] = check.isoformat()
            row["us_age"] = {k: cutoff_age_status(us.get(k, {}), check, cutoff, 15) for k in US_REQUIRED}
            row["tx_age"] = (cutoff_age_status(tx, check, cutoff, 10)
                             if tx.get("data_kind") == "tick" else "MISSING_TICK")
    except (ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError):
        row["package"] = "MISSING_OR_INVALID"
    return row


def audit(ref, start, now):
    if git("rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("Full git history required")
    ref = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    days = sessions(start)
    rows = []
    for prev, day in zip(days, days[1:]):
        rows.append(inspect(ref, day, "morning", f"predictions/{prev}/evening.md", now))
        rows.append(inspect(ref, day, "evening", f"predictions/{day}/morning.md", now))
    return dict(revision=ref, checked_at=now.isoformat(), rows=rows,
                verified_parent_links=sum(r["chain"] == "VERIFIED" for r in rows),
                timely_packages=sum(r["package"] == "ON_TIME" for r in rows),
                timely_originals=sum(r["original_timing"] == "ON_TIME" for r in rows),
                late_originals=sum(r["original_timing"] == "LATE" for r in rows),
                pending=sum(r["chain"] == "PENDING" for r in rows),
                acceptance="REVIEW_REQUIRED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("--ref", default="origin/data/snapshots")
    args = parser.parse_args()
    print(json.dumps(audit(args.ref, args.start, datetime.now(TW)), indent=2))
