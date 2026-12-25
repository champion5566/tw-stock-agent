from datetime import date, datetime, timedelta
from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import yaml

from scripts import asia_intraday_session as session
from scripts.publish_overlay import overlay


DAY = date(2026, 12, 28)
REQUEST_PATH = "preparation/requests/2026-12-28/morning.json"
REQUEST = {"schema_version": "preparation-request-v1", "slot": "morning",
           "requested_at_taipei": "2026-12-28T08:20:00+08:00"}


def at(hour, minute, second=0, day=DAY):
    return datetime(day.year, day.month, day.day, hour, minute, second, tzinfo=session.TW)


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now

    def wait(self, seconds):
        self.now += timedelta(seconds=seconds)


def payload(start, end, status="PARTIAL"):
    return {"schema_version": "asia-intraday-v1", "status": status,
            "collected_at_taipei": start.isoformat(), "completed_at_taipei": end.isoformat(),
            "markets": {"tw": {"TAIEX": {"status": "MISSING"}},
                        "jp": {"Nikkei": {"status": "MISSING"}},
                        "kr": {"KOSPI": {"status": "MISSING"}}}, "errors": []}


class SessionGateTests(TestCase):
    def test_reuses_request_event_with_independent_backup(self):
        self.assertEqual(session.gate("push", {}, at(8, 21), [REQUEST_PATH], REQUEST), "START")
        self.assertEqual(session.gate("schedule", {"schedule": session.BACKUP_CRON}, at(8, 28)), "START")
        self.assertEqual(session.gate("schedule", {"schedule": "*/10 1-4 * * 1-5"}, at(9, 10)),
                         "SKIP_UNSUPPORTED_TRIGGER")

    def test_late_same_day_request_still_has_remaining_slots(self):
        self.assertEqual(session.gate("push", {}, at(10, 2), [REQUEST_PATH], REQUEST), "START")
        self.assertEqual(session.gate("push", {}, at(14, 52), [REQUEST_PATH], REQUEST), "SKIP_OUTSIDE_WINDOW")

    def test_wrong_date_duplicate_request_future_or_evening_denied(self):
        self.assertEqual(session.gate("push", {}, at(8, 24), ["preparation/requests/2026-12-24/morning.json"],
                                      REQUEST), "SKIP_REQUEST_PATH")
        self.assertEqual(session.gate("push", {}, at(8, 24), [REQUEST_PATH, REQUEST_PATH], REQUEST),
                         "SKIP_REQUEST_PATH")
        self.assertEqual(session.gate("push", {}, at(8, 21), [REQUEST_PATH],
                                      {**REQUEST, "requested_at_taipei": at(8, 22).isoformat()}),
                         "SKIP_REQUEST_INVALID")
        self.assertEqual(session.gate("push", {}, at(8, 24), [REQUEST_PATH],
                                      {**REQUEST, "slot": "evening"}), "SKIP_REQUEST_INVALID")
        self.assertEqual(session.gate("push", {}, at(8, 24), [REQUEST_PATH],
                                      {**REQUEST, "requested_at_taipei": "2026-12-28T08:20:00"}),
                         "SKIP_REQUEST_TIMESTAMP")

    def test_holiday_and_preparation_boundary(self):
        holiday = at(9, 0, day=date(2026, 12, 25))
        self.assertEqual(session.gate("schedule", {"schedule": session.BACKUP_CRON}, holiday),
                         "SKIP_MARKET_CLOSED")
        self.assertEqual(session.gate("schedule", {"schedule": session.BACKUP_CRON}, at(8, 19)),
                         "SKIP_OUTSIDE_WINDOW")

    def test_workflow_preserves_separate_existing_entrypoint(self):
        config = yaml.safe_load(Path(".github/workflows/asia-intraday.yml").read_text())
        triggers = config.get("on", config.get(True))
        self.assertEqual(triggers["push"]["branches"], ["main"])
        self.assertEqual(triggers["push"]["paths"], ["preparation/requests/**/morning.json"])
        self.assertEqual(triggers["schedule"], [{"cron": session.BACKUP_CRON}])
        self.assertLessEqual(config["jobs"]["collect"]["timeout-minutes"], 360)
        self.assertFalse(config["concurrency"]["cancel-in-progress"])


class SessionLoopTests(TestCase):
    def run_fake(self, clock, initial=(), fail=None, advance=0):
        saved, called, rows = dict.fromkeys(initial, True), [], []

        def capture(slot):
            called.append(slot)
            started = clock()
            if slot == fail:
                raise subprocess.TimeoutExpired("capture", 480)
            clock.wait(advance)
            return payload(started, clock())

        def publish(slot, value):
            self.assertTrue(session.valid_observation(slot, value))
            self.assertNotIn(slot, saved)
            saved[slot] = value

        count = session.run_session(DAY, clock, clock.wait, lambda slot: slot in saved,
                                    capture, publish, rows.append)
        return count, saved, called, rows

    def test_08_20_one_start_lands_all_28_only_during_slots(self):
        clock = Clock(at(8, 20))
        count, saved, called, rows = self.run_fake(clock, advance=20)
        self.assertEqual(count, 28)
        self.assertEqual(called, session.slots(DAY))
        self.assertTrue(all(v["source_status"] == "PARTIAL" for v in rows))
        self.assertEqual(called[0], at(9, 0))
        self.assertEqual(called[-1], at(13, 30))
        self.assertEqual(len(saved), 28)

    def test_delayed_trigger_does_not_backfill_earlier_slots(self):
        count, _, called, rows = self.run_fake(Clock(at(10, 2)))
        self.assertEqual(count, 22)
        self.assertEqual(called[0], at(10, 0))
        self.assertEqual(rows[0]["state"], "MISSED")
        self.assertEqual(rows[6]["collected_at_taipei"], at(10, 2).isoformat())

    def test_restart_preserves_completed_slots_and_duplicate_does_not_fetch(self):
        first = session.slots(DAY)[:7]
        count, _, called, rows = self.run_fake(Clock(at(10, 5)), initial=first)
        self.assertEqual(count, 28)
        self.assertEqual(called[0], at(10, 10))
        self.assertTrue(all(r["state"] == "ALREADY_PUBLISHED" for r in rows[:7]))

    def test_timeout_is_one_missing_slot_and_next_still_runs(self):
        count, _, called, rows = self.run_fake(Clock(at(8, 25)), fail=at(9, 10))
        self.assertEqual(count, 27)
        self.assertEqual(rows[1]["state"], "ERROR")
        self.assertEqual(rows[1]["error_type"], "TimeoutExpired")
        self.assertIn(at(9, 20), called)

    def test_capture_crossing_slot_not_published(self):
        clock = Clock(at(13, 29, 50))
        count, _, called, rows = self.run_fake(clock, advance=20)
        self.assertEqual(count, 1)
        self.assertEqual(called[0], at(13, 20))
        self.assertEqual(rows[-2]["state"], "CAPTURE_OUTSIDE_SLOT")
        self.assertEqual(rows[-1]["state"], "PUBLISHED_READBACK")

    def test_late_existing_invalid_no_false_receipt(self):
        self.assertFalse(session.valid_observation(at(9, 0), payload(at(9, 0), at(9, 10))))
        self.assertFalse(session.valid_observation(at(13, 30), payload(at(13, 30), at(13, 39))))
        self.assertFalse(session.valid_observation(at(9, 0), payload(at(8, 59), at(9, 0))))
        self.assertFalse(session.valid_observation(at(9, 0), payload(at(9, 0), at(8, 59))))

    def test_offline_publish_overlay_dedup_and_report_preservation(self):
        with TemporaryDirectory() as tmp:
            source, target = Path(tmp) / "out", Path(tmp) / "snapshots"
            path = source / session.archive_path(at(9, 0))
            original = target / DAY.isoformat() / "morning.json"
            original.parent.mkdir(parents=True)
            original.write_text('{"unchanged":true}')
            first = payload(at(9, 0), at(9, 1))
            session.write_json(path, first)
            overlay(source, target)
            session.write_json(path, payload(at(9, 2), at(9, 3)))
            overlay(source, target)
            self.assertEqual(json.loads((target / session.archive_path(at(9, 0))).read_text()), first)
            self.assertEqual(original.read_text(), '{"unchanged":true}')

    def test_archive_retains_run_id_attempt_and_patrol_filename_contract(self):
        with patch.dict("os.environ", {"GITHUB_RUN_ID": "123", "GITHUB_RUN_ATTEMPT": "2"}):
            a = session.archive_path(at(9, 0))
            b = session.archive_path(at(9, 10))
            self.assertRegex(a.name, r"^123-2-[a-f0-9]{32}\.json$")
            self.assertNotEqual(a, b)
        with patch.dict("os.environ", {"GITHUB_RUN_ID": "456", "GITHUB_RUN_ATTEMPT": "1"}):
            self.assertNotEqual(a, session.archive_path(at(9, 0)))
            with patch.object(session, "fetch_observations", return_value=[a.as_posix()]), \
                    patch.object(session, "git", return_value=json.dumps(payload(at(9, 0), at(9, 1)))):
                self.assertTrue(session.remote_exists(at(9, 0)))

    def test_remote_existing_slot_validates_payload_and_legacy(self):
        slot = at(9, 0)
        stable = session.archive_path(slot).as_posix()
        old = str(session.archive_path(slot).parent / "123-1-old.json")
        with patch.object(session, "fetch_observations", return_value=[stable]), \
                patch.object(session, "git", return_value=json.dumps(payload(slot, at(9, 1)))):
            self.assertTrue(session.remote_exists(slot))
        with patch.object(session, "fetch_observations", return_value=[old]), \
                patch.object(session, "git", return_value=json.dumps(payload(slot, at(9, 1)))):
            self.assertTrue(session.remote_exists(slot))
        with patch.object(session, "fetch_observations", return_value=[stable]), \
                patch.object(session, "git", return_value=json.dumps(payload(slot, at(9, 11)))):
            with self.assertRaises(ValueError):
                session.remote_exists(slot)

    def test_publisher_failure_is_not_counted_and_does_not_stop_future(self):
        clock = Clock(at(13, 20))
        rows = []
        def publish(slot, value):
            if slot == at(13, 20):
                raise subprocess.CalledProcessError(1, "publish")
        count = session.run_session(DAY, clock, clock.wait, lambda _: False,
                                    lambda _: payload(clock(), clock()), publish, rows.append)
        self.assertEqual(count, 1)
        self.assertEqual(rows[-2]["state"], "ERROR")
        self.assertEqual(rows[-1]["state"], "PUBLISHED_READBACK")
