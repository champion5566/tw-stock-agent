from datetime import datetime
from unittest import TestCase

from collect_flow_in_identity import SOURCES, capture


CLOCK = datetime.fromisoformat("2026-12-14T08:20:00+08:00")


class IdentityEvidenceTests(TestCase):
    def capture(self, feeds, preview=False):
        info = [{"stock_id": "2330", "industry_category": "半導體業", "type": "twse", "date": "2026-12-14"}]
        return capture(["2330"], clock=lambda: CLOCK, load_official=lambda url: feeds.get(url, []),
                       load_finmind=lambda *args: info, preview=preview)["2026-12-14"]["2330"]

    def test_complete_responses_without_dated_clearance_stay_data_gap(self):
        quote = self.capture({SOURCES["TWSE_ALTERED_TRADING"]: [{"Code": "2330"}]})
        self.assertEqual(quote["industry"], "半導體業")
        self.assertEqual(quote["restriction"], "DATA_GAP")
        self.assertEqual(quote["restriction_date"], "2026-12-14")
        self.assertEqual(quote["observed_at"], CLOCK.isoformat())
        self.assertEqual(quote["restriction_observed_at"], CLOCK.isoformat())

    def test_dated_disposition_can_flag_restriction_and_preview_is_explicit(self):
        quote = self.capture({SOURCES["TWSE_DISPOSITION"]: [
            {"Code": "2330", "Date": "1151211", "DispositionPeriod": "115/12/14～115/12/18"}]}, preview=True)
        self.assertEqual(quote["restriction"], "RESTRICTED")
        self.assertEqual(quote["snapshot_status"], "PREVIEW_ONLY")

    def test_future_or_expired_disposition_never_matches(self):
        quote = self.capture({SOURCES["TWSE_DISPOSITION"]: [
            {"Code": "2330", "Date": "1151215", "DispositionPeriod": "115/12/14～115/12/18"},
            {"Code": "2330", "Date": "1151210", "DispositionPeriod": "115/12/08～115/12/12"}]})
        self.assertEqual(quote["restriction"], "DATA_GAP")

    def test_after_open_fails_without_touching_provider(self):
        with self.assertRaisesRegex(ValueError, "before market open"):
            capture(["2330"], clock=lambda: CLOCK.replace(hour=9), load_official=lambda u: self.fail(u))
