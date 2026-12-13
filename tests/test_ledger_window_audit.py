import unittest
from datetime import date, datetime
from unittest.mock import patch

from ledger_window_audit import TW, inspect, sessions, verify_link


class WindowTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(sessions(date(2026, 12, 14)),
                         ["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"])

    def test_pending(self):
        row = inspect("none", "2026-12-14", "morning", "p", datetime(2026, 12, 14, 8, tzinfo=TW))
        self.assertEqual(row["chain"], "PENDING")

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
