from datetime import datetime
from unittest import TestCase

from quote_quality import TW
from session_calendar import calendar, completed_session, session_close


class TaiwanClosureTests(TestCase):
    def test_typhoon_and_substitute_holiday_link_october_22_to_27(self):
        cal = calendar("XTAI")
        for day in ("2026-10-23", "2026-10-26"):
            with self.subTest(day=day):
                self.assertFalse(cal.is_session(day))
                with self.assertRaises(ValueError):
                    session_close("XTAI", day)
        self.assertEqual(cal.next_session("2026-10-22").date().isoformat(), "2026-10-27")

    def test_before_reopening_prior_close_is_october_22(self):
        for day in (23, 26, 27):
            with self.subTest(day=day):
                self.assertEqual(completed_session("XTAI", datetime(2026, 10, day, 8, 50, tzinfo=TW))["date"],
                                 "2026-10-22")
        self.assertEqual(completed_session("XTAI", datetime(2026, 10, 27, 14, tzinfo=TW))["date"],
                         "2026-10-27")
