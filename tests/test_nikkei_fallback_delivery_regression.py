from datetime import datetime
import json
from pathlib import Path
from unittest import TestCase

from regional_quotes import select_regional


class NikkeiFallbackTests(TestCase):
    def test_11_20_archived_fallback_rejected_through_delivery(self):
        # Snapshot 855d870:2026-11-20/observations/cross-morning/
        # 44645044429-1-22219676c2154f308f9051ba4267afe9.json
        fixture = json.loads((Path(__file__).parent / "fixtures/nikkei-2026-11-20.json").read_text())
        candidates = fixture["observations"]
        selection = select_regional(candidates["regional"], candidates["global_yahoo"],
                                    datetime.fromisoformat(fixture["collection_at"]))
        diagnostics = selection["regional_selection"]
        self.assertFalse(diagnostics["fallback_qualified_through_delivery"])
        self.assertEqual(diagnostics["fallback_rejection_reason"], "NOT_FRESH_THROUGH_DELIVERY")
        self.assertEqual(selection["status"], "DELAYED_REFERENCE")
        self.assertEqual(selection["latest_bar_at_taipei"], "2026-11-20T08:12:00+08:00")

    def test_missing_timestamp_is_distinct_from_source_failure(self):
        checked = datetime.fromisoformat("2026-11-20T08:28:00+08:00")
        for status, reason in (("PASS", "NO_VERIFIABLE_TIMESTAMP"), ("ERROR", "ERROR")):
            with self.subTest(status=status):
                selected = select_regional({}, {"status": status, "price": 100}, checked)
                self.assertEqual(selected["regional_selection"]["fallback_rejection_reason"], reason)
