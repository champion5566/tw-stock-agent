"""Interpret a pinned teacher run without changing prediction or settlement records."""
from datetime import date, datetime
import subprocess

from ledger_window_audit import audit
from paired_research import paired
from report_contract import DELIVERY_TIMES
from report_handoff import MODELS, TW
from session_calendar import calendar


def session_state(day):
    try:
        return "SESSION" if calendar("XTAI").is_session(day) else "MARKET_CLOSED"
    except (ValueError, OverflowError):
        return "UNVERIFIABLE"


def timing(row, day, slot, now, session):
    if row["status"] != "MISSING":
        return row
    if session != "SESSION":
        return {**row, "status": session}
    due = datetime.combine(date.fromisoformat(day), DELIVERY_TIMES[slot], TW)
    return {**row, "status": "NOT_DUE" if now < due else "MISSING", "due_at": due.isoformat()}


def research(formal):
    revision = formal["active_model_revision"]
    rows = [r for r in formal["rows"] if r["model_revision"] == revision]
    metrics = {}
    for key in sorted(MODELS):
        values = paired(rows, key)
        metrics[key] = {k: v for k, v in values.items() if k not in ("dates", "missing_dates")}
    latest = rows[-1] if rows else None
    return {
        "model_revision": revision, "calibration": "UNVERIFIED",
        "eligibility_rule": "Qualified preopen ledger or original morning prediction. "
                            "A report bundle cannot certify itself. Evening text is not the scoring source.",
        "latest_formal": {k: latest[k] for k in ("date", "original_ref")} if latest else None,
        "paired_metrics": metrics,
    }


def recent_links(ref, day, now):
    try:
        cal = calendar("XTAI")
        end = cal.date_to_session(day, direction="previous")
        start = cal.session_offset(end, -4).date()
        window = audit(ref, start, now)
        return {"start": start.isoformat(), "end": end.date().isoformat(),
                **{k: window[k] for k in ("verified_parent_links", "timely_packages", "timely_originals",
                                           "late_originals", "pending", "acceptance")},
                "exceptions": [{k: row.get(k) for k in ("date", "slot", "package", "chain", "reason",
                                                        "original_timing", "original_offset_seconds",
                                                        "published", "delivery_ack")}
                               for row in window["rows"] if row["chain"] != "PENDING"
                               and (row["chain"] != "VERIFIED" or row["package"] != "ON_TIME"
                                    or row["original_timing"] != "ON_TIME")]}
    except (ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        return {"acceptance": "UNVERIFIABLE", "reason": type(exc).__name__}
