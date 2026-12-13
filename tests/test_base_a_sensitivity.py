import unittest
from base_a_cost_sensitivity import sensitivity


class SensitivityTests(unittest.TestCase):
    def setUp(self):
        self.group = dict(trade_date="2026-12-10", industry="test", cohort="restriction_data_gap",
                          candidates={"n": 2, "median_open_to_close_net_pct": .1}, controls={"n": 0})
        self.data = dict(cost_bps_assumption=52.1, data_revision="fixture", matched_groups=[self.group])

    def test_translation_no_imputation(self):
        sample, empty = sensitivity(self.data)["rows"]
        self.assertEqual(sample["cohort"], "restriction_data_gap")
        self.assertEqual(list(sample["median_open_close_net_pct_by_bps"].values()), [.3, .1, -.1, -.4])
        self.assertEqual(list(empty["median_open_close_net_pct_by_bps"].values()), [None]*4)

    def test_no_matches(self):
        self.data["matched_groups"] = []
        self.assertEqual(sensitivity(self.data)["rows"], [])

    def test_invalid(self):
        self.group["candidates"] = {"n": 1}
        with self.assertRaises(ValueError):
            sensitivity(self.data)
        self.data["cost_bps_assumption"] = 0
        with self.assertRaises(ValueError):
            sensitivity(self.data)
