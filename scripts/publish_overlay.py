"""Overlay snapshots without replacing historical files; archive report retries.

This records a pre-push check, not a delivery or publication acknowledgment.
Consumers must also check the data-branch commit time against the report cutoff.
"""
import json
import os
import shutil
import sys
from datetime import datetime, time
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4
from zoneinfo import ZoneInfo

TW = ZoneInfo('Asia/Taipei')
LATEST = {Path('evaluations/daily-audit-latest.json'), Path('ledger/model_scoreboard.json')}


def timestamp(value):
    try:
        stamp = datetime.fromisoformat(value)
        return stamp if stamp.tzinfo else None
    except (TypeError, ValueError):
        return None


def write_opening_entry(path, entry):
    """Validate and atomically create an opening ledger without replacing a file."""
    from opening_baseline import settle
    from report_handoff import MODELS

    stamp = timestamp(entry["generated_at_taipei"])
    if stamp is None:
        raise ValueError("Missing timezone-aware opening generation time")
    local = stamp.astimezone(TW)
    if (entry.get("date") != path.stem or local.date().isoformat() != path.stem
            or not time(8, 20) <= local.time() <= time(8, 38)):
        raise ValueError("Opening ledger date or generation time does not qualify")
    if not str(entry.get("run_id", "")).isdigit() or set(entry["models"]) != MODELS:
        raise ValueError("Missing run ID or complete model set")
    previous = entry["previous_close"]
    for model in entry["models"].values():
        settle(model["center"], previous, previous)

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".tmp",
                                dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(entry, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def rank(report):
    readiness = report.get('readiness', {})
    cutoff = timestamp(readiness.get('cutoff_taipei'))
    generated = timestamp(report.get('generated_at_taipei'))
    checked = timestamp(report.get('publication_check_at_taipei'))
    start = {"morning": time(8, 20), "evening": time(22, 50)}.get(report.get("scenario"))
    in_window = bool(
        start and generated and cutoff
        and generated.astimezone(TW).date() == cutoff.astimezone(TW).date()
        and generated.astimezone(TW).time() >= start
    )
    timely = bool(in_window and cutoff and generated and checked and generated <= checked <= cutoff
                  and readiness.get('sections', {}).get('cutoff', {}).get('status') == 'PASS'
                  and report.get('execution_kind') != 'CURRENT_TIME_PREVIEW')
    passed = sum(s.get('status') == 'PASS' for s in readiness.get('sections', {}).values())
    return timely, passed, generated.isoformat() if generated else ''


def overlay(source, target, now=None):
    now = now or datetime.now(TW)
    for path in sorted(source.rglob('*.json')):
        relative = path.relative_to(source)
        if relative.parts[0] in {"adhoc", "calibration", "facts"} or relative.name.startswith("intraday-verify-"):
            # Shadow diagnostics are local to the verification run.
            continue
        destination = target / relative
        if relative.parts[:2] == ("ledger", "opening"):
            local = now.astimezone(TW)
            if (len(relative.parts) != 3 or local.date().isoformat() != relative.stem
                    or local.time() > time(8, 38) or destination.exists()):
                continue
            try:
                write_opening_entry(destination, json.loads(path.read_text(encoding="utf-8")))
            except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
                print(f"::warning title=Opening ledger skipped::{relative}: {exc}")
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        canonical = len(relative.parts) == 3 and relative.parts[0] == 'reports' and relative.name in ('morning.json', 'evening.json')
        if relative in LATEST:
            incoming = json.loads(path.read_text())
            existing = json.loads(destination.read_text()) if destination.exists() else {}
            generated = timestamp(incoming.get('generated_at_taipei'))
            previous = timestamp(existing.get('generated_at_taipei'))
            if generated is None:
                raise ValueError(f'{relative}: missing generation timestamp')
            if previous is None or generated > previous:
                shutil.copyfile(path, destination)
            continue
        if not canonical:
            if destination.exists():
                print('SNAPSHOT_PRESERVED', relative)
            else:
                shutil.copyfile(path, destination)
            continue
        incoming = json.loads(path.read_text())
        incoming['publication_check_at_taipei'] = now.isoformat()
        incoming['publication_status'] = 'PENDING_PUSH_AND_READBACK'
        incoming['timing_eligible_at_publish_check'] = rank(incoming)[0]
        incoming['formal_sample_eligible'] = False
        incoming['formal_sample_note'] = 'Require original pre-open ledger, qualified inputs, and data-branch commit timestamp <= cutoff; pipeline alone does not certify a prediction.'
        generated = timestamp(incoming.get('generated_at_taipei'))
        incoming['mechanical_facts_expected'] = bool(
            incoming.get('execution_kind') == 'REPORT'
            and incoming.get('scenario') == relative.stem
            and generated and generated.astimezone(TW).date().isoformat() == relative.parts[1]
            and incoming['timing_eligible_at_publish_check'])
        body = json.dumps(incoming, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        archive = destination.parent / 'publication-observations' / destination.stem
        archive.mkdir(parents=True, exist_ok=True)
        (archive / (uuid4().hex + '.json')).write_text(body)
        if not destination.exists():
            destination.write_text(body)
            print('REPORT_SELECTED', relative, 'timely=', rank(incoming)[0])
            if incoming['mechanical_facts_expected']:
                try:
                    from scripts.mechanical_facts import create
                    create(target, relative, body, incoming)
                    print('MECHANICAL_FACTS_CREATED', relative)
                except Exception as exc:
                    # Facts are an independent layer; do not lose the canonical report.
                    print(f'::warning title=Mechanical facts failed::{relative}: {type(exc).__name__}')
        else:
            print('REPORT_PRESERVED', relative, 'retry archived')


if __name__ == '__main__':
    overlay(Path(sys.argv[1]), Path(sys.argv[2]))
