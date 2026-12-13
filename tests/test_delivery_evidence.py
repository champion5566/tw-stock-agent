import unittest
from datetime import datetime

from delivery_evidence import check


class ReceiptTests(unittest.TestCase):
    row = dict(date="2026-12-11", slot="morning", run_id="123", report_sha="a"*40,
               original_sha="b"*40, original_blob="c"*40, package="ON_TIME",
               published="2026-12-11T08:39:00+08:00")
    receipt = dict(row, source="PLATFORM_RECEIPT", event="DELIVERED", receipt_sha256="e"*64,
                   delivered_at="2026-12-11T08:40:00+08:00")

    def evaluate(self, *items):
        result = check(self.row, items, datetime.fromisoformat("2026-12-11T08:41:00+08:00"))
        self.assertEqual(result["delivery_ack"], "UNKNOWN")
        self.assertNotIn("receipt_sha256", result)
        return result["evidence"]

    def test_match_requires_authentication(self):
        self.assertEqual(self.evaluate(self.receipt), "MATCHED_PENDING_AUTHENTICATION")
        self.assertEqual(self.evaluate(), "NO_MATCH")

    def test_wrong_revision_or_reuse(self):
        self.assertEqual(self.evaluate(dict(self.receipt, original_blob="d"*40)), "NO_MATCH")
        self.assertEqual(self.evaluate(self.receipt, self.receipt), "AMBIGUOUS")
        self.assertEqual(self.evaluate(self.receipt, dict(self.receipt, run_id="12")), "UNSUPPORTED_OR_REUSED")

    def test_false_delivery(self):
        for field in [dict(source="GITHUB"), dict(event="SENT"), dict(delivered_at=self.row["date"]),
                      dict(delivered_at="2026-12-11T08:42:00+08:00"),
                      dict(delivered_at="2026-12-11T08:38:00+08:00")]:
            self.assertFalse(self.evaluate(dict(self.receipt, **field)).startswith("MATCHED"))
