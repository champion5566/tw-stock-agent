import unittest
from unittest.mock import mock_open, patch
from contextlib import redirect_stdout
from io import StringIO
import json
from datetime import datetime

from scripts.preparation_gate import decision, evening_request_wait
from scripts.publish_overlay import rank


def moment(day, clock):
    return datetime.fromisoformat(f"{day}T{clock}+08:00")


class PreparationGateTests(unittest.TestCase):
    def setUp(self):
        self.day = "2026-11-25"
        self.ready = {
            "scenario": "morning", "execution_kind": "REPORT",
            "generated_at_taipei": "2026-11-25T08:28:16+08:00",
            "readiness": {"data_readiness": "DATA_READY", "sections": {"cutoff": {"status": "PASS"}}},
        }

    def test_early_evening_request_waits_up_to_five_minutes(self):
        for clock, expected in (("22:44:59", 0), ("22:45:00", 300),
                                ("22:45:37", 263), ("22:50:00", 0),
                                ("22:58:00", 0)):
            with self.subTest(clock=clock):
                self.assertEqual(evening_request_wait(
                    "evening", "REQUEST_PREPARATION", moment(self.day, clock)), expected)
        for slot, kind, day in (("evening", "SCHEDULED_PREPARATION", self.day),
                                ("evening", "PREVIEW", self.day),
                                ("morning", "REQUEST_PREPARATION", self.day),
                                ("evening", "REQUEST_PREPARATION", "2026-11-28")):
            self.assertEqual(evening_request_wait(slot, kind, moment(day, "22:45:37")), 0)

    def test_gate_entry_rechecks_window_and_duplicates_after_wait(self):
        for wake, exists, expected in (
            ("22:50:00", False, "COLLECT"),
            ("22:50:00", True, "SKIP_DUPLICATE_READY"),
            ("22:58:00", False, "SKIP_OUTSIDE_WINDOW"),
            ("22:49:59", False, "SKIP_OUTSIDE_WINDOW"),
        ):
            with self.subTest(wake=wake, exists=exists):
                start = moment(self.day, "22:45:37")
                checked = moment(self.day, wake)
                path = f"preparation/requests/{self.day}/evening.json"
                event = json.dumps({"before": "base", "after": "head"})
                request = json.dumps({"schema_version": "preparation-request-v1",
                                      "slot": "evening", "requested_at_taipei": start.isoformat()})
                def read(p):
                    return event if str(p) == "event.json" else request
                ready = {**self.ready, "scenario": "evening",
                         "generated_at_taipei": f"{self.day}T22:50:00+08:00"}
                target = "scripts.preparation_gate."
                out = StringIO()
                with (patch.dict("os.environ", {"GITHUB_EVENT_PATH": "event.json",
                                                  "GITHUB_EVENT_NAME": "push",
                                                  "GITHUB_ENV": "env", "GITHUB_OUTPUT": "output"}),
                      patch("pathlib.Path.read_text", autospec=True, side_effect=read),
                      patch("pathlib.Path.write_text"), patch("builtins.open", mock_open()),
                      patch(target + "subprocess.run"),
                      patch(target + "subprocess.check_output", return_value=path),
                      patch(target + "datetime") as clock,
                      patch(target + "sleep") as sleeper,
                      patch(target + "published_bundle", return_value=(
                          ready, f"{self.day}T22:50:00+08:00", "source")
                          if exists else (None, None, "source")) as published,
                      redirect_stdout(out)):
                    clock.now.side_effect = [start, checked, checked]
                    from scripts.preparation_gate import main
                    main()
                sleeper.assert_called_once_with(263)
                self.assertEqual(published.called, wake == "22:50:00")
                self.assertIn(f'"decision": "{expected}"', out.getvalue())

    def test_retries_resume_from_a_committed_complete_bundle(self):
        now = moment(self.day, "08:34:00")
        committed = "2026-11-25T00:28:24+00:00"
        for kind in ("REQUEST_PREPARATION", "SCHEDULED_PREPARATION"):
            result = decision("morning", kind, now, self.ready, committed)
            self.assertEqual(result, "SKIP_DUPLICATE_READY")
        for invalid in (None, "2026-11-25T00:39:00+00:00", "2026-11-24T00:28:00+00:00"):
            self.assertEqual(decision("morning", "SCHEDULED_PREPARATION", now, self.ready, invalid), "COLLECT")

    def test_stale_source_keeps_backup_eligible(self):
        self.ready["readiness"]["data_readiness"] = "DATA_PARTIAL"
        self.assertEqual(decision("morning", "SCHEDULED_PREPARATION", moment(self.day, "08:34:00"),
                                  self.ready, "2026-11-25T00:28:24+00:00"), "COLLECT")

    def test_cross_midnight_scheduled_run_cannot_collect_next_day(self):
        start = moment("2026-11-17", "00:27:33")
        self.assertEqual(decision("evening", "SCHEDULED_PREPARATION", start), "SKIP_OUTSIDE_WINDOW")
        self.assertEqual(decision("evening", "PREVIEW", start), "COLLECT")
        self.assertEqual(decision("evening", "REQUEST_PREPARATION", moment(self.day, "22:58:01")),
                         "SKIP_OUTSIDE_WINDOW")

    def test_early_evening_cannot_rank_as_timely_even_if_legacy_cutoff_passed(self):
        record = {**self.ready, "scenario": "evening", "generated_at_taipei": "2026-11-25T07:41:40+08:00",
                  "publication_check_at_taipei": "2026-11-25T07:41:43+08:00"}
        record["readiness"]["cutoff_taipei"] = "2026-11-25T22:58:00+08:00"
        self.assertFalse(rank(record)[0])
