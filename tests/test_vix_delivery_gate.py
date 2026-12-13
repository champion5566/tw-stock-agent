from datetime import datetime, timedelta
from unittest import TestCase

from report_scenarios import build_report
from test_report_contract import fixture


class VixDeliveryGateTests(TestCase):
    def test_only_disclosed_bounded_vix_delay_can_be_nonblocking(self):
        for age, expected, section in ((15, "PASS", "PASS"), (16, "DELAYED", "PASS"),
                                       (30, "DELAYED", "PASS"), (31, "STALE", "PARTIAL"),
                                       (None, "MISSING", "PARTIAL"), (1, "OBSERVATION_AFTER_CUTOFF", "PARTIAL")):
            with self.subTest(age=age):
                checked, market, cross = fixture("evening")
                delivery = checked.replace(hour=23, minute=0)
                cross["assets"]["us"]["VIX"] = ({"price": 100, "latest_bar_at_taipei":
                                                (delivery - timedelta(minutes=age)).isoformat()} if age else {})
                us = build_report("evening", market, cross=cross, checked_at=checked)["readiness"]["sections"]["us_intraday"]
                self.assertEqual((us["items"]["VIX"], us["status"]), (expected, section))
                self.assertEqual(us.get("nonblocking_delayed", []), ["VIX"] if expected == "DELAYED" else [])

    def test_delayed_non_vix_still_blocks(self):
        checked, market, cross = fixture("evening")
        for name in ("VIX", "SOX"):
            cross["assets"]["us"][name]["latest_bar_at_taipei"] = checked.replace(minute=40).isoformat()
        us = build_report("evening", market, cross=cross, checked_at=checked)["readiness"]["sections"]["us_intraday"]
        self.assertEqual(us["items"]["SOX"], "DELAYED")
        self.assertEqual(us["status"], "PARTIAL")
