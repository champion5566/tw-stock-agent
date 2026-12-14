import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import model_scoreboard as scoreboard
from teacher_context import TW, session_state, timing, research


class TeacherContextTests(unittest.TestCase):
    def test_closures(self):
        for day in ("2026-12-13", "2026-10-23", "2026-10-26"):
            self.assertEqual(session_state(day), "MARKET_CLOSED")
        self.assertEqual(session_state("2026-12-14"), "SESSION")
        with patch("teacher_context.calendar", side_effect=ValueError):
            self.assertEqual(session_state("2026-12-14"), "UNVERIFIABLE")

    def test_due_edges_and_existing_errors(self):
        def status(slot, hour, minute, original="MISSING"):
            now = datetime(2026, 12, 14, hour, minute, tzinfo=TW)
            return timing({"status": original}, "2026-12-14", slot, now, "SESSION")["status"]
        self.assertEqual(status("morning", 8, 39), "NOT_DUE")
        self.assertEqual(status("morning", 8, 40), "MISSING")
        self.assertEqual(status("evening", 22, 59), "NOT_DUE")
        self.assertEqual(status("evening", 23, 0), "MISSING")
        for original in ("PASS", "NOT_TIMELY", "INVALID"):
            self.assertEqual(status("evening", 19, 0, original), original)

    @patch("model_scoreboard.publication", side_effect=ValueError)
    @patch("model_scoreboard.git", return_value="existing.json")
    def test_corrupt_report_not_hidden(self, *_):
        row, _ = scoreboard.published("ref", "2026-12-14", "evening")
        self.assertEqual(row["status"], "INVALID")

    @patch("teacher_context.recent_links", return_value={})
    @patch("model_scoreboard.published", return_value=({"status": "MISSING"}, {}))
    @patch("model_scoreboard.formal_records", return_value={})
    @patch("model_scoreboard.replay_records", return_value=[])
    @patch("model_scoreboard.audit_closes")
    @patch("model_scoreboard.official_open_loader")
    def test_weekend_and_pre_evening(self, loader, closes, *_):
        loader.return_value.return_value = {}
        handoff = dict(data_revision="rev", repair_gate={}, checkpoints={})
        with TemporaryDirectory() as root:
            for day, expected in ((13, "MARKET_CLOSED"), (14, "NOT_DUE")):
                now = datetime(2026, 12, day, 19, tzinfo=TW)
                result, daily = scoreboard.generate("rev", now.date().isoformat(), handoff, Path(root), now)
                self.assertEqual(daily["stock_close_regression"]["status"], expected)
                self.assertEqual(daily["report_timing"]["evening"]["status"], expected)
                self.assertNotIn("| evening |", scoreboard.summary(result, daily))
                if day == 13:
                    loader.return_value.assert_not_called()
                    self.assertEqual(daily["opening_settlement"]["status"], expected)
                else:
                    self.assertEqual(daily["opening_settlement"]["status"], "PENDING")
                    self.assertEqual(daily["report_timing"]["morning"]["status"], "MISSING")
        closes.assert_not_called()

    def test_qualified_revision_only(self):
        rows = [dict(date="2026-12-11", original_ref="ref:ledger/opening/2026-12-11.json",
                     model_revision=rev, scores={"V0-CARRY": dict(signed_error=1, absolute_error=1,
                                                                  direction_match=False)})
                for rev in ("old", "active")]
        info = research(dict(active_model_revision="active", rows=rows))
        self.assertEqual(info["paired_metrics"]["V0-CARRY"]["n"], 1)
        self.assertEqual(info["latest_formal"]["original_ref"], rows[-1]["original_ref"])
        self.assertEqual(info["calibration"], "UNVERIFIED")
