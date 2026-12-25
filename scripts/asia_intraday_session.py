"""One Taipei trading-session runner; provider calls and publication are bounded.

No new provider, report, prediction, ledger, or schedule state is written. A
slot has a stable logical identity; a restart consults the existing data branch.
"""
import argparse
import json
import os
from datetime import date, datetime, time, timedelta
from pathlib import Path
import subprocess
import sys
from time import sleep

from quote_quality import TW
from session_calendar import calendar

BACKUP_CRON = "27 0 * * 1-5"
OPEN = time(9)
STOP = time(13, 39)
EARLIEST_START = time(8, 20)
MORNING_REQUEST_CUTOFF = time(8, 38)
SLOT_COUNT = 28


def slots(day):
    first = datetime.combine(day, OPEN, TW)
    return [first + timedelta(minutes=10 * i) for i in range(SLOT_COUNT)]


def deadline(slot):
    return min(slot + timedelta(minutes=10), datetime.combine(slot.date(), STOP, TW))


def within(slot, now):
    return slot <= now < deadline(slot)


def archive_path(slot):
    # Keep the existing run-attempt-32hex archive format so patrol can join
    # file names to actual GitHub workflow runs. The suffix is deterministic
    # within a run, while restart deduplication uses actual slot clocks.
    run = os.getenv("GITHUB_RUN_ID", "0")
    attempt = os.getenv("GITHUB_RUN_ATTEMPT", "1")
    if not (run.isascii() and run.isdigit() and attempt.isascii() and attempt.isdigit()):
        raise ValueError("Invalid run/attempt identity")
    suffix = slot.strftime("%Y%m%d%H%M").ljust(32, "0")
    return Path(slot.date().isoformat()) / "observations" / "asia-intraday" / f"{run}-{attempt}-{suffix}.json"


def local_clock():
    return datetime.now(TW)


def parse_clock(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("Naive observation timestamp")
    return stamp.astimezone(TW)


def valid_observation(slot, payload):
    """Actual clocks, not slot labels, determine eligibility."""
    try:
        start = parse_clock(payload["collected_at_taipei"])
        end = parse_clock(payload["completed_at_taipei"])
        return (payload["schema_version"] == "asia-intraday-v1"
                and payload["status"] in {"PASS", "PARTIAL"}
                and isinstance(payload["markets"], dict)
                and all(isinstance(payload["markets"].get(region), dict)
                        and payload["markets"][region] for region in ("tw", "jp", "kr"))
                and slot <= start <= end < deadline(slot))
    except (KeyError, TypeError, ValueError):
        return False


def gate(event_name, event, now, changed=(), request=None, is_session=None):
    is_session = is_session or calendar("XTAI").is_session
    if not is_session(now.date().isoformat()):
        return "SKIP_MARKET_CLOSED"
    if not EARLIEST_START <= now.time() < STOP:
        return "SKIP_OUTSIDE_WINDOW"
    if event_name == "schedule":
        return "START" if event.get("schedule") == BACKUP_CRON else "SKIP_UNSUPPORTED_TRIGGER"
    if event_name != "push":
        return "SKIP_UNSUPPORTED_TRIGGER"
    expected = f"preparation/requests/{now.date().isoformat()}/morning.json"
    matching = [p for p in changed if p.startswith("preparation/requests/") and p.endswith(".json")]
    if matching != [expected] or not isinstance(request, dict):
        return "SKIP_REQUEST_PATH"
    try:
        stamp = parse_clock(request["requested_at_taipei"])
    except (KeyError, TypeError, ValueError):
        return "SKIP_REQUEST_TIMESTAMP"
    if (request.get("schema_version") != "preparation-request-v1"
            or request.get("slot") != "morning"
            or stamp.date() != now.date() or stamp > now
            or not EARLIEST_START <= stamp.time() <= MORNING_REQUEST_CUTOFF):
        return "SKIP_REQUEST_INVALID"
    # A delayed but genuine same-day morning request can collect only remaining slots.
    return "START"


def run_session(day, clock, wait, exists, capture, publish, record):
    """Inject clocks and I/O for offline testing; never fill missed slots."""
    completed = 0
    for slot in slots(day):
        state = "MISSED"
        detail = {}
        try:
            # Bound waits and recheck the actual clock after every wake.
            while clock() < slot:
                now = clock()
                if now.date() != day:
                    raise ValueError("Clock moved outside target session")
                wait(min(60, max(0, (slot - now).total_seconds())))
            now = clock()
            if not within(slot, now):
                # A restart in a later slot can still recognise earlier published
                # observations, but cannot make fresh calls for missed slots.
                if exists(slot):
                    state = "ALREADY_PUBLISHED"
            elif exists(slot):
                state = "ALREADY_PUBLISHED"
            elif within(slot, clock()):
                payload = capture(slot)
                if not valid_observation(slot, payload) or not within(slot, clock()):
                    state = "CAPTURE_OUTSIDE_SLOT"
                else:
                    payload = {**payload, "session_slot_taipei": slot.isoformat()}
                    detail["source_status"] = payload["status"]
                    detail["collected_at_taipei"] = payload["collected_at_taipei"]
                    detail["completed_at_taipei"] = payload["completed_at_taipei"]
                    publish(slot, payload)
                    state = "PUBLISHED_READBACK"
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            state = "ERROR"
            detail["error_type"] = type(exc).__name__
        if state in {"PUBLISHED_READBACK", "ALREADY_PUBLISHED"}:
            completed += 1
        record({"slot_taipei": slot.isoformat(), "state": state,
                "checked_at_taipei": clock().isoformat(), **detail})
    return completed


def git(*args, timeout=30):
    return subprocess.check_output(["git", *args], text=True, timeout=timeout)


def current_request(event):
    before, after = event["before"], event["after"]
    try:
        git("cat-file", "-e", before)
    except subprocess.CalledProcessError:
        git("fetch", "origin", before)
    changed = git("diff", "--name-only", "--diff-filter=A", before, after).splitlines()
    expected = f"preparation/requests/{local_clock().date().isoformat()}/morning.json"
    request = json.loads(Path(expected).read_text(encoding="utf-8")) if expected in changed else None
    return changed, request


def fetch_observations(slot):
    """Read existing archives, including the old UUID-named observations."""
    git("fetch", "origin", "refs/heads/data/snapshots")
    prefix = archive_path(slot).parent.as_posix() + "/"
    names = git("ls-tree", "-r", "--name-only", "FETCH_HEAD", "--", prefix).splitlines()
    return names


def remote_exists(slot):
    names = fetch_observations(slot)
    stable = archive_path(slot).as_posix()
    if stable in names:
        payload = json.loads(git("show", f"FETCH_HEAD:{stable}"))
        if not valid_observation(slot, payload):
            raise ValueError("Existing slot archive has invalid clocks/schema")
        return True
    for name in names:
        if not name.endswith(".json"):
            continue
        if valid_observation(slot, json.loads(git("show", f"FETCH_HEAD:{name}"))):
            return True
    return False


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False, default=str) + "\n",
                    encoding="utf-8")


def capture(slot):
    # A subprocess deadline prevents a blocked provider from swallowing future slots.
    evidence = Path("session-evidence") / archive_path(slot)
    remaining = (deadline(slot) - local_clock()).total_seconds()
    if remaining <= 0:
        raise ValueError("Slot elapsed before capture")
    subprocess.run([sys.executable, "-m", "scripts.asia_intraday_session",
                    "--capture-slot", slot.isoformat(), "--capture-output", str(evidence)],
                   check=True, timeout=min(480, remaining))
    return json.loads(evidence.read_text(encoding="utf-8"))


def worker(slot, output):
    from collect_asia_intraday import collect, scheduled_window
    now = local_clock()
    if slot not in slots(now.date()) or not within(slot, now) or not scheduled_window(now):
        raise ValueError("Worker outside current legal slot")
    write_json(output, collect(local_clock))


def publish(slot, payload):
    # The existing publisher can overlay everything under out/. Refuse unrelated
    # JSON instead of risking a mixed report/ledger commit.
    if any(Path("out").rglob("*.json")):
        raise ValueError("Unexpected output already present")
    path = Path("out") / archive_path(slot)
    write_json(path, payload)
    try:
        expected = path.read_text(encoding="utf-8")
        subprocess.run(["bash", "scripts/publish_snapshots.sh"], check=True,
                       timeout=120, env={**os.environ, "REPORT_SLOT": "asia-intraday"})
        fetch_observations(slot)
        actual = git("show", f"FETCH_HEAD:{archive_path(slot).as_posix()}")
        if actual != expected:
            raise ValueError("Published slot readback differs")
    finally:
        path.unlink(missing_ok=True)


def record(row):
    print("ASIA_SESSION_SLOT", json.dumps(row, ensure_ascii=False, sort_keys=True), flush=True)
    with Path("session-receipts.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-slot")
    parser.add_argument("--capture-output", type=Path)
    args = parser.parse_args()
    if args.capture_slot:
        if not args.capture_output:
            parser.error("--capture-output required")
        worker(parse_clock(args.capture_slot), args.capture_output)
        return 0
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    event_name = os.environ["GITHUB_EVENT_NAME"]
    now = local_clock()
    changed, request = current_request(event) if event_name == "push" else ([], None)
    decision = gate(event_name, event, now, changed, request)
    print("ASIA_SESSION_GATE", decision, now.isoformat(), flush=True)
    if decision != "START":
        return 0
    count = run_session(now.date(), local_clock, sleep, remote_exists, capture, publish, record)
    print(f"ASIA_SESSION_RECEIPT {count}/{SLOT_COUNT}", flush=True)
    return 0 if count == SLOT_COUNT else 1


if __name__ == "__main__":
    raise SystemExit(main())
