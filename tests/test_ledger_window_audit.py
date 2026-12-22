import unittest
from datetime import date, datetime
from unittest.mock import patch

from ledger_window_audit import TW, inspect, original_timing, sessions, verify_link


class WindowTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(sessions(date(2026, 12, 14)),
                         ["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"])

    def test_pending(self):
        row = inspect("none", "2026-12-14", "morning", "p", datetime(2026, 12, 14, 8, tzinfo=TW))
        self.assertEqual(row["chain"], "PENDING")
        self.assertEqual(row["original_timing"], "PENDING")

    def test_original_cutoff_and_delivery_are_different(self):
        morning = datetime(2026, 12, 22, 8, 40, tzinfo=TW)
        evening = datetime(2026, 12, 22, 23, 0, tzinfo=TW)
        for stamp, slot, due, expected in (
            (morning.replace(minute=38, second=26), "morning", morning, "ON_TIME"),
            (morning, "morning", morning, "ON_TIME"),
            (morning.replace(second=1), "morning", morning, "LATE"),
            (morning.replace(hour=9, minute=0), "morning", morning, "OUT_OF_SESSION"),
            (morning.replace(minute=19), "morning", morning, "OUT_OF_SESSION"),
            (evening, "evening", evening, "ON_TIME"),
            (evening.replace(minute=5, second=29), "evening", evening, "LATE"),
            (evening.replace(day=23, hour=0), "evening", evening, "OUT_OF_SESSION"),
            (evening.replace(hour=22, minute=49), "evening", evening, "OUT_OF_SESSION"),
        ):
            with self.subTest(stamp=stamp):
                self.assertEqual(original_timing(stamp, slot, due), expected)

    @patch("ledger_window_audit.git", return_value="")
    @patch("ledger_window_audit.read_original")
    def test_original_timing_independent_from_missing_parent(self, read, _git):
        child = ("sha", datetime(2026, 12, 22, 8, 38, 26, tzinfo=TW), "blob", {})
        read.side_effect = [child, ValueError("MISSING")]
        row = inspect("none", "2026-12-22", "morning", "p", datetime(2026, 12, 22, 9, tzinfo=TW))
        self.assertEqual(row["original_timing"], "ON_TIME")
        self.assertEqual(row["original_offset_seconds"], -94)
        self.assertEqual(row["chain"], "UNVERIFIABLE")
        self.assertEqual(row["reason"], "PARENT_MISSING")
        self.assertEqual(row["delivery_ack"], "UNKNOWN")

    @patch("ledger_window_audit.git", return_value="")
    @patch("ledger_window_audit.read_original", side_effect=ValueError("MISSING"))
    def test_missing_original(self, *_):
        row = inspect("none", "2026-12-22", "morning", "p", datetime(2026, 12, 22, 9, tzinfo=TW))
        self.assertEqual(row["original_timing"], "MISSING")
        self.assertEqual(row["delivery_ack"], "UNKNOWN")
        self.assertNotIn("original_offset_seconds", row)

    @patch("ledger_window_audit.git")
    def test_parent(self, git):
        parent = ("a", 1, "blob", {"report_id": "p"})
        child = ("b", 2, "c", {"parent_ref": "a"*40 + ":path", "parent_report_id": "p"})
        git.return_value = "blob"
        self.assertEqual(verify_link(child, parent, "path"), "VERIFIED")
        git.return_value = "wrong"
        self.assertEqual(verify_link(child, parent, "path"), "PARENT_BLOB_MISMATCH")
        self.assertNotEqual(verify_link(child, parent, "other"), "VERIFIED")
        child[3]["parent_report_id"] = None
        self.assertNotEqual(verify_link(child, parent, "path"), "VERIFIED")

    @patch("ledger_window_audit.read_original", side_effect=ValueError)
    @patch("ledger_window_audit.git", return_value="")
    def test_empty(self, *_):
        row = inspect("none", "2026-12-14", "morning", "p", datetime(2026, 12, 14, 9, tzinfo=TW))
        self.assertEqual(row["package"], "MISSING_OR_INVALID")
        self.assertEqual(row["chain"], "UNVERIFIABLE")
