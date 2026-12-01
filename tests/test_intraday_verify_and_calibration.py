from contextlib import redirect_stdout
from datetime import datetime, timedelta
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import backtest_baseline
from calibration_tracker import track
from intraday_verify import GRADE, verify
from quote_quality import TW
import research_ledger
from scripts.publish_overlay import overlay

DAY = "2026-12-01"
PREVIOUS = "2026-11-30"
V0, V1 = "V0-CARRY", "V1-TX-ZERO-BASIS"
V2, V3 = "V2-CROSS-BLEND", "V3-SHRINK-075"
ROOT = Path(__file__).resolve().parents[1]


def fixture():
    ledger = {"date": DAY, "generated_at_taipei": DAY + "T08:28:18+08:00",
              "previous_close": 40000, "run_id": "123",
              "models": {key: {"center": center} for key, center in
                         zip((V0, V1, V2, V3), (40000, 39800, 40400, 40300))}}
    quotes = {"quotes": {
        "TAIEX": {"source": "TWSE_MIS", "status": "PASS", "trade_time": DAY + "T09:09:30+08:00",
                  "open": 40200, "price": 40100},
        "2330": {"source": "TWSE_MIS", "status": "PASS", "trade_time": DAY + "T09:09:30+08:00",
                 "price": 99, "volume_raw": "1200"},
    }, "futures": {"TXFR1": {"open_0845": {
        "status": "PASS", "source": "Shioaji", "trade_time": DAY + "T08:45:00+08:00", "price": 40250,
    }}}}
    return ledger, quotes


def official(day, previous, predicted_gap, actual_gap):
    return {"date": day, "actual": previous + actual_gap,
            "actual_ref": "https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date=20261201",
            "scores": {V0: {"signed_error": -actual_gap},
                       V2: {"signed_error": predicted_gap - actual_gap}}}


class IntradayAndCalibrationTests(unittest.TestCase):
    def test_cli_provisional_errors_and_idempotent_read_only_ledger(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger, quotes = fixture()
            path = root / "ledger/opening" / f"{DAY}.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(ledger))
            original = path.read_bytes()
            quote_path = root / "quotes.json"
            quote_path.write_text(json.dumps(quotes))
            out = root / "out"
            prior = out / PREVIOUS / "research-evening.json"
            prior.parent.mkdir(parents=True)
            prior.write_text(json.dumps({"trade_date": PREVIOUS, "features": {
                "2330": {"daily_source_date": PREVIOUS, "latest_close": 100}},
                "hypotheses": [{"id": "H1", "code": "2330", "status": "UNTESTED",
                                 "label": "PRICE_VOLUME_EXPANSION", "observed_on": PREVIOUS}]}))
            cmd = [sys.executable, str(ROOT / "intraday_verify.py"), "--ledger-root", str(root),
                   "--quotes", str(quote_path), "--at", DAY + "T09:10:00+08:00", "--out", str(out)]
            run = subprocess.run(cmd, check=True, capture_output=True, text=True)
            result_path = out / DAY / "intraday-verify-0910.json"
            saved = result_path.read_bytes()
            result = json.loads(saved)
            self.assertEqual(result["evidence_grade"], GRADE)
            self.assertEqual([result["scores"][key]["signed_error"] for key in (V0, V1, V2, V3)],
                             [-200, -400, 200, 100])
            self.assertEqual(result["realized_opening_basis"], 50)
            self.assertEqual(result["intraday_fade_ratio"], -0.5)
            self.assertEqual(result["v2_realized_shrink_ratio"], 0.5)
            self.assertEqual(result["stocks"]["2330"]["volume"], 1200)
            self.assertEqual(len(result["stocks"]), 9)
            self.assertEqual(result["hypotheses"][0]["status"], "INTRADAY_REVERSING")
            self.assertIn("| V2-CROSS-BLEND | 200.00 | 200.00 |", run.stdout)
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(result_path.read_bytes(), saved)
            self.assertEqual((out / DAY / "intraday-verify-latest.json").read_bytes(), saved)
            state = out / "calibration/calibration_state.json"
            state.parent.mkdir(parents=True)
            state.write_text("{}")
            published = root / "published"
            overlay(out, published)
            self.assertFalse((published / DAY / result_path.name).exists())
            self.assertFalse((published / DAY / "intraday-verify-latest.json").exists())
            self.assertFalse((published / "calibration/calibration_state.json").exists())

    def test_null_basis_and_fade_with_unqualified_tx_and_small_gap(self):
        ledger, quotes = fixture()
        quotes["quotes"]["TAIEX"]["open"] = 40005
        quotes["futures"]["TXFR1"] = {"open": 40250, "status": "PASS",
                                      "source": "Shioaji", "trade_time": DAY + "T09:09:30+08:00"}
        now = datetime.fromisoformat(DAY + "T09:10:00+08:00")
        result = verify(ledger, quotes, now, "post_open")
        self.assertIsNone(result["realized_opening_basis"])
        self.assertIsNone(result["intraday_fade_ratio"])
        self.assertEqual(verify(None, {}, now, "post_open")["status"], "NO_LOCKED_OPENING_LEDGER")
        quotes["quotes"]["TAIEX"]["trade_time"] = PREVIOUS + "T09:09:30+08:00"
        self.assertEqual(verify(ledger, quotes, now, "post_open")["status"], "NO_VALID_INTRADAY_TAIEX")

    def test_lambda_clamps_and_never_persists_provisional_or_noisy_updates(self):
        low = official("2026-11-26", 40000, 400, -4000)
        high = official("2026-11-27", 40000, 400, 4000)
        noise = official(PREVIOUS, 40000, 100, -2000)
        provisional = {"date": DAY, "checked_at_taipei": DAY + "T09:10:00+08:00", "window": "post_open",
                       "evidence_grade": GRADE, "formal_sample_eligible": False,
                       "v2_predicted_return_pct": 1, "v2_realized_shrink_ratio": -10}
        self.assertEqual(track({"formal": {"rows": [low]}}, [])["dynamic_shrink_lambda"], 0.45)
        official_scoreboard = {"formal": {"rows": [noise, low, high]}, "replay": {"rows": [
            official(DAY, 40000, 400, -8000)]}}
        state = track(official_scoreboard, [provisional, provisional])
        self.assertEqual(state["dynamic_shrink_lambda"], 0.95)
        self.assertEqual(state["lambda_official_update_dates"], ["2026-11-26", "2026-11-27"])
        self.assertEqual(state["provisional_preview"]["dynamic_shrink_lambda"], 0.45)
        self.assertEqual(state, track(official_scoreboard, [provisional]))

    def test_regime_counts_dates_once_and_basis_uses_official_cash_open(self):
        base = datetime.fromisoformat("2026-11-24T12:25:00+08:00")
        times = [base + timedelta(days=i) for i in range(5)]
        rows = [official(t.date().isoformat(), 40000, 400, 100) for t in times]
        quotes = [{"date": t.date().isoformat(), "checked_at_taipei": t.isoformat(), "window": "midday",
                   "evidence_grade": GRADE, "formal_sample_eligible": False,
                   "taiex_open": 40200, "taiex_current": 40100 if i < 4 else 40300,
                   "tx_0845_open": 40200} for i,t in enumerate(times)]
        state = track({"formal": {"rows": rows}}, [*quotes, quotes[0]])
        self.assertEqual(state["realized_opening_basis_ewma"], 100)
        self.assertEqual(len(state["basis_eligible_dates"]), 5)
        self.assertTrue(state["regime_flags"]["CONSECUTIVE_OVERESTIMATE_BIAS"])
        self.assertTrue(state["regime_flags"]["INTRADAY_FADE_REGIME"])

    def test_cross_midnight_research_and_backtest_keep_formal_files(self):
        now = datetime(2026, 12, 1, 0, 31, tzinfo=TW)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            directory = root / "out" / DAY
            directory.mkdir(parents=True)
            source = directory / "evening.json"
            source.write_text(json.dumps({"fetched_at_taipei": now.isoformat(), "stocks": {"2330": {
                "daily_ohlcv": {"source_date": PREVIOUS, "status": "PRIOR_SESSION",
                                "data": {"date": PREVIOUS}}}}}))
            original = b'{"formal":true}'
            for prefix in ("research", "backtest"):
                (directory / f"{prefix}-evening.json").write_bytes(original)
            old_cwd = Path.cwd()
            try:
                os.chdir(root)
                with patch.dict(os.environ, {"SOURCE_SNAPSHOT": f"out/{DAY}/evening.json",
                                             "REPORT_SLOT": "evening"}), redirect_stdout(io.StringIO()):
                    research_ledger.main()
                    backtest_baseline.main()
            finally:
                os.chdir(old_cwd)
            for prefix in ("research", "backtest"):
                self.assertEqual((directory / f"{prefix}-evening.json").read_bytes(), original)
                manual = directory / f"{prefix}-evening-manual.json"
                self.assertEqual(json.loads(manual.read_text())["slot"], "evening-manual")
