import unittest
from paired_research import review, historical_coverage


def sample(day, rev, value):
    scores = {"V0-CARRY": dict(signed_error=day, absolute_error=day, direction_match=False)}
    if value is not None:
        scores["V2-CROSS-BLEND"] = dict(signed_error=value, absolute_error=abs(value), direction_match=True)
    return dict(date=f"2026-12-{day:02}", scores=scores, model_revision=rev,
                actual_ref="https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201")


class TestPairs(unittest.TestCase):
    def setUp(self):
        self.rows = [sample(3, "x", -4), sample(2, "x", None), sample(1, "x", 3), sample(4, "y", 55)]
        self.board = dict(date="2026-12-11", formal=dict(rows=self.rows), replay=dict(rows=self.rows[:1]))

    def test_pairs(self):
        stats = review(self.board)["formal"]["x"]["all"]["V2-CROSS-BLEND"]
        self.assertEqual(stats["dates"], ["2026-12-01", "2026-12-03"])
        self.assertEqual((stats["paired_v0_mae"], stats["mae_vs_v0"], stats["p90_ae"]), (2, 1.5, 4))
        self.assertAlmostEqual(stats["rmse"], 12.5**.5)

    def test_reject_bad_dates(self):
        for day in (1, 12):
            self.rows.append(sample(day, "x", 0))
            with self.assertRaises(ValueError):
                review(self.board)
            self.rows.pop()

    def test_prior_only(self):
        self.assertEqual(historical_coverage([1]*20 + [100], .8), dict(n=1, rate=0))
        self.assertIsNone(historical_coverage([1]*20, .5)["rate"])

    def test_bad_values(self):
        self.rows[0]["scores"]["V2-CROSS-BLEND"]["absolute_error"] = float("nan")
        self.assertEqual(review(self.board)["formal"]["x"]["all"]["V2-CROSS-BLEND"]["n"], 1)
