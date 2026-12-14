import json
from contextlib import chdir
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import pandas as pd

from intraday_verify import yahoo_taiex
from scripts.publish_overlay import overlay
from scripts.recover_intraday import grid, recover, save, universe

DAY = "2026-12-14"
START = datetime.fromisoformat(DAY + "T09:00:00+08:00")
AFTER = START + timedelta(hours=6)
TW = [("TAIEX", "^TWII", "XTAI")]


class RecoveryTests(TestCase):
    def test_closed_sessions_and_unfinished_days_make_no_calls(self):
        load = Mock()
        for day, when in (("2026-10-23", AFTER), ("2026-12-12", AFTER),
                          (DAY, START), (DAY, AFTER.replace(tzinfo=None))):
            with self.assertRaises(ValueError):
                recover(day, when, load)
        load.assert_not_called()

    def test_exchange_lunch_and_full_universe(self):
        self.assertEqual(len(grid(DAY, "XTAI")), 28)
        self.assertEqual(len(grid(DAY, "XTKS")), 22)
        self.assertEqual(len(list(universe())), 19)
        self.assertEqual(grid(DAY, "XTAI")[-1].strftime("%H:%M"), "13:30")

    def test_wrong_day_unstamped_non_grid_invalid_and_conflicting_values(self):
        rows = [(START + timedelta(minutes=m), {"Close": price}) for m, price in
                [(-1440, 123), (1, 9), (0, 101), (0, 101), (10, 2), (10, 3),
                 (20, 0), (30, float("nan")), (40, float("inf")), (50, -1)]]
        rows.append((START.replace(tzinfo=None), {"Close": 9}))
        result = recover(DAY, AFTER, lambda *_: rows, TW)
        item = result["symbols"]["TAIEX"]
        self.assertEqual(item["minute_closes"], {"09:00": 101})
        self.assertEqual(item["conflicts"], ["09:10"])
        self.assertEqual(len(item["missing"]), 27)
        self.assertFalse(result["formal_sample_eligible"])
        self.assertFalse(result["is_live"])

    def test_partial_outage_and_no_unfinished_minute(self):
        def load(ticker, day):
            if ticker != "^TWII":
                raise OSError("fixture")
            return [(START, {"Close": 1}), (START + timedelta(minutes=270), {"Close": 2})]
        result = recover(DAY, START + timedelta(minutes=270), load)
        self.assertEqual(result["recovered"], 1)
        self.assertEqual(result["symbols"]["KOSPI"]["status"], "ERROR")
        self.assertEqual(result["symbols"]["TOPIX"]["status"], "NO_VERIFIED_FEED")
        self.assertIn("13:30", result["symbols"]["TAIEX"]["missing"])

    @patch("yfinance.Ticker")
    def test_same_reader_distinguishes_first_open_and_minute_close(self, ticker):
        history = ticker.return_value.history
        history.return_value = pd.DataFrame({"Open": [90, 100], "Close": [101, 102]},
                                            index=pd.to_datetime(["2026-12-13T01:00Z", DAY+"T01:00Z"]))
        self.assertEqual(yahoo_taiex(DAY)["open"], 100)
        self.assertEqual(history.call_args.kwargs["period"], "1d")
        result = recover(DAY, AFTER, symbols=TW)
        self.assertEqual(history.call_args.kwargs["end"], "2026-12-15")
        self.assertEqual(result["symbols"]["TAIEX"]["minute_closes"], {"09:00": 102})

    def test_stable_replay_preserves_prior_versions_and_never_publishes(self):
        result = recover(DAY, AFTER, lambda *_: [(START, {"Close": 9})], TW)
        with TemporaryDirectory() as tmp, chdir(tmp):
            path = save(result, AFTER)
            first = path.read_bytes()
            self.assertEqual(path, save(result, AFTER + timedelta(minutes=5)))
            updated = recover(DAY, AFTER, lambda *_: [(START, {"Close": 10})], TW)
            self.assertNotEqual(path, save(updated, AFTER))
            self.assertEqual(first, path.read_bytes())
            self.assertEqual(json.loads(first)["evidence_grade"], "RETROSPECTIVE_ONLY")
            target = Path(tmp)/"snapshots"
            overlay(Path(tmp)/"out", target)
            self.assertFalse(list(target.rglob("*.json")))
