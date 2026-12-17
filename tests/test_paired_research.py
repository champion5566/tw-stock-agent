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


class InputCohortTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(sample(i, "x", -10), actual=100) for i in (3, 1, 2)]

    def forecast(self, row):
        weights = {"SOX": 1} if row["date"].endswith("02") else {"SOX": .6, "TX": .4}
        return {"model_revision": "x", "models": {
            "V0-CARRY": {"center": 100 + row["scores"]["V0-CARRY"]["signed_error"]},
            "V2-CROSS-BLEND": {"center": 90, "inputs": dict.fromkeys(weights, 0), "weights": weights}}}

    def test_same_revision_missing_tx_and_changed_weights_are_separate(self):
        from paired_research import input_cohorts
        result = input_cohorts(self.rows, self.forecast)
        full, partial = result["groups"]
        self.assertEqual(full["models"]["V2-CROSS-BLEND"]["paired_v0_mae"], 2)
        self.assertEqual(full["models"]["V0-CARRY"]["dates"], ["2026-12-01", "2026-12-03"])
        self.assertEqual(partial["models"]["V1-TX-ZERO-BASIS"]["n"], 0)
        self.assertEqual(partial["weights"], {"SOX": 1})
        def changed(row):
            f = self.forecast(row)
            if row["date"].endswith("03"):
                f["models"]["V2-CROSS-BLEND"]["weights"] = {"SOX": .5, "TX": .5}
            return f
        self.assertEqual(len(input_cohorts(self.rows, changed)["groups"]), 3)

    def test_missing_revision_bad_inputs_and_replaced_forecasts_do_not_mix(self):
        from paired_research import input_cohorts
        self.rows[0]["model_revision"] = "legacy-unversioned"
        self.rows[1]["actual"] = 101
        def load(row):
            f = self.forecast(row)
            if row["date"].endswith("02"):
                f["models"]["V2-CROSS-BLEND"]["inputs"] = {"SOX": float("nan")}
            return f
        result = input_cohorts(self.rows, load)
        self.assertFalse(result["groups"])
        self.assertEqual(set(result["excluded"].values()), {"UNVERSIONED", "SCORE_MISMATCH", "INVALID_INPUTS"})

    def test_read_only_original_commit(self):
        from paired_research import archived_morning
        from unittest.mock import patch
        row = dict(self.rows[0], original_ref="abc:ledger/opening/2026-12-03.json")
        with patch("report_handoff.original", return_value={"ref": row["original_ref"]}), \
             patch("model_scoreboard.published", return_value=({"status": "NOT_TIMELY"}, {})) as read:
            self.assertIsNone(archived_morning("snapshot", row))
            read.assert_called_once_with("abc", row["date"], "morning")
