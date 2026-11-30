from datetime import datetime
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import yaml

from instruments import REPORT_STOCKS
from model_scoreboard import BASELINE, MODELS, TW, formal_records, lock_opening, preopen, score
from scripts.publish_overlay import overlay
from stock_close_regression import ALL_URL, TPEX_URL, audit_closes, load_official_closes

DAY = "2026-11-30"
OTHER = "2026-11-27"
MODEL = "V1-TX-ZERO-BASIS"


def forecast(day=DAY, center=103):
    return {"date": day, "previous_close": 100, "original_ref": f"original/{day}",
            "models": {key: {"center": 100 if key == BASELINE else center} for key in MODELS}}


def actual(day, value):
    return {"source_date": day, "status": "PASS", "open": value,
            "source": "TWSE MI_5MINS_HIST", "ref": f"source/{day}"}


class ScoreboardTests(unittest.TestCase):
    def test_lock_and_git_overlay_never_replace_original(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out, target = root / "out", root / "snapshots"
            report = {"scenario": "morning", "execution_kind": "REPORT",
                      "generated_at_taipei": f"{DAY}T08:30:00+08:00",
                      "execution_evidence": {"run_id": "123"},
                      "readiness": {"sections": {"cutoff": {"status": "PASS"}}},
                      "opening_forecast": forecast()}
            self.assertEqual(lock_opening(report, DAY, out), "CREATED")
            rel = Path(f"ledger/opening/{DAY}.json")
            original = (out / rel).read_bytes()
            report["opening_forecast"] = forecast(center=110)
            self.assertEqual(lock_opening(report, DAY, out), "EXISTS")
            self.assertEqual((out / rel).read_bytes(), original)
            now = datetime(2026, 11, 30, 8, 31, tzinfo=TW)
            overlay(out, target, now)
            (out / rel).write_text('{"retry":true}')
            overlay(out, target, now)
            self.assertEqual((target / rel).read_bytes(), original)
            (target / rel).unlink()
            overlay(out, target, now.replace(minute=39))
            self.assertFalse((target / rel).exists())

    def test_late_lock_and_late_git_commit_do_not_qualify(self):
        with TemporaryDirectory() as tmp:
            report = {"scenario": "morning", "execution_kind": "REPORT",
                      "generated_at_taipei": f"{DAY}T08:39:00+08:00",
                      "execution_evidence": {"run_id": "123"},
                      "readiness": {"sections": {"cutoff": {"status": "PASS"}}},
                      "opening_forecast": forecast()}
            self.assertEqual(lock_opening(report, DAY, Path(tmp)), "NOT_QUALIFIED")
        entry = {**forecast(), "run_id": "123", "generated_at_taipei": f"{DAY}T08:31:00+08:00"}
        self.assertIsNone(preopen({"text": json.dumps(entry), "published": f"{DAY}T08:39:00+08:00"}, DAY))

    def test_numeric_original_wins_over_markdown_on_same_date(self):
        paths = f"ledger/opening/{DAY}.json\npredictions/{DAY}/morning.md"
        entry = {**forecast(), "run_id": "123", "generated_at_taipei": f"{DAY}T08:31:00+08:00"}
        record = {"text": json.dumps(entry), "published": f"{DAY}T08:32:00+08:00", "ref": "numeric"}
        with patch("model_scoreboard.git", return_value=paths), patch("model_scoreboard.original", return_value=record), patch("model_scoreboard.qualify") as qualify:
            self.assertEqual(formal_records("sha", DAY)[DAY]["original_ref"], "numeric")
            qualify.assert_not_called()

    def test_paired_mae_bias_and_direction_deduplicate_without_mixing_replay(self):
        data = score([forecast(OTHER, 99), forecast(DAY), forecast(DAY, 110)],
                     [forecast(DAY, 105)],
                     lambda day: actual(day, 102 if day == DAY else 96))
        self.assertEqual(data["formal"]["dates"], [OTHER, DAY])
        self.assertEqual(data["formal"]["windows"]["all"]["models"][MODEL],
                         {"n": 2, "mae": 2, "bias": 2, "direction_rate": 1, "mae_vs_v0": -1})
        self.assertEqual(data["replay"]["n"], 1)
        self.assertEqual(data["formal"]["leading_model"], "INSUFFICIENT_SAMPLE")

    def test_stale_official_open_is_pending(self):
        result = score([forecast()], [], lambda _: actual(OTHER, 102))
        self.assertEqual(result["formal"]["n"], 0)
        self.assertEqual(result["formal"]["pending_dates"], [DAY])

    def test_six_stock_official_dates_and_otc_routes(self):
        prices = dict(zip(REPORT_STOCKS, ("61.00", "217.35", "27.73", "1,005.00", "49.65", "295.00")))
        listed = REPORT_STOCKS[:4]
        openapi = [{"Code": code, "Date": "1151130", "ClosingPrice": prices[code]} for code in listed]

        def fetch(url):
            if url == ALL_URL:
                return openapi
            self.assertTrue(url.startswith(TPEX_URL))
            code = next(code for code in REPORT_STOCKS if f"code={code}" in url)
            return {"code": code, "tables": [{"fields": ["日 期", "收盤"], "data": [["115/11/30", prices[code]]]}]}

        bundle = {"target_session_date": DAY, "stocks": {
            code: {"daily_ohlcv": {"status": "PASS", "source_date": DAY, "data": {
                "date": DAY, "stock_id": code, "close": value.replace(",", "")}}}
            for code, value in prices.items()
        }}
        with patch("stock_close_regression.read_json", side_effect=fetch):
            result = audit_closes(bundle, lambda day: load_official_closes(day, REPORT_STOCKS), REPORT_STOCKS)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(set(result["symbols"]), set(REPORT_STOCKS))
        self.assertTrue(all(row["source_date"] == DAY for row in result["symbols"].values()))

    def test_previous_day_reports_and_snapshots_are_preserved(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out, target = root / "out", root / "snapshots"
            paths = [Path(f"reports/{OTHER}/morning.json"), Path(f"{OTHER}/morning.json")]
            for path in paths:
                for base, body in ((out, '{"incoming": true}'), (target, '{"existing": true}')):
                    (base / path).parent.mkdir(parents=True, exist_ok=True)
                    (base / path).write_text(body)
            overlay(out, target, datetime(2026, 11, 30, 8, 31, tzinfo=TW))
            self.assertTrue(all((target / path).read_text() == '{"existing": true}' for path in paths))

    def test_verified_handoff_reuses_only_matching_session_without_network(self):
        from model_scoreboard import official_open_loader
        from teacher_audit import DATED_URL
        ref = DATED_URL.format("20261101") + "#session=" + OTHER
        handoff = {"chain": [{"date": OTHER, "actual": 100, "actual_ref": ref,
                              "settlement_status": "OFFICIAL_SETTLED"}]}
        with patch("model_scoreboard.fetch_official_month", return_value=[]) as month, \
                patch("model_scoreboard.fetch_official", return_value=[]):
            load = official_open_loader({}, handoff)
            self.assertEqual(load(OTHER)["open"], 100)
            month.assert_not_called()
            self.assertEqual(load(DAY), {})

    def test_opening_failure_keeps_report_publishable_and_excludes_bad_ledger(self):
        workflow = Path(__file__).resolve().parents[1] / ".github/workflows/cross-market.yml"
        steps = next(job["steps"] for job in yaml.safe_load(workflow.read_text())["jobs"].values()
                     if any(step.get("id") == "opening-lock" for step in job["steps"]))
        lock = next(step for step in steps if step.get("id") == "opening-lock")
        publish = next(step for step in steps if step.get("name") == "Publish versioned data snapshot")
        self.assertTrue(lock["continue-on-error"])
        self.assertEqual(
            publish["if"],
            "${{ !cancelled() && steps.preparation.outputs.collect == 'true' && "
            "github.ref == 'refs/heads/main' && env.PREPARATION_KIND != 'PREVIEW' && "
            "(steps.bundle.outcome == 'success' || (env.REPORT_SLOT == 'nightclose' && success())) }}",
        )

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Exercise the workflow error path without accessing any external service.
            (root / "model_scoreboard.py").write_text("raise OSError('injected lock failure')\n")
            failed = subprocess.run(["bash", "-e", "-c", lock["run"]], cwd=root,
                                    capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("injected lock failure", failed.stderr)
            self.assertIn("::error title=Opening ledger lock failed::", failed.stdout)

            out, target = root / "out", root / "snapshots"
            report_path = Path(f"reports/{DAY}/morning.json")
            ledger_path = Path(f"ledger/opening/{DAY}.json")
            report = {"scenario": "morning", "execution_kind": "REPORT",
                      "generated_at_taipei": f"{DAY}T08:30:00+08:00",
                      "readiness": {"cutoff_taipei": f"{DAY}T08:38:00+08:00",
                                    "sections": {"cutoff": {"status": "PASS"}}},
                      "execution_evidence": {"run_id": "123"},
                      "opening_forecast": forecast()}
            with patch("scripts.publish_overlay.json.dump") as dump:
                def fail_after_partial_write(entry, stream, **kwargs):
                    stream.write('{"models":')
                    raise OSError("injected partial write")
                dump.side_effect = fail_after_partial_write
                with self.assertRaisesRegex(OSError, "injected partial write"):
                    lock_opening(report, DAY, out)
            self.assertEqual(list((out / ledger_path.parent).iterdir()), [])

            (out / report_path.parent).mkdir(parents=True)
            (out / report_path).write_text(json.dumps(report))
            now = datetime(2026, 11, 30, 8, 31, tzinfo=TW)
            for bad in ('{"models":', '{"models":{}}'):
                with self.subTest(bad=bad):
                    (out / ledger_path).write_text(bad)
                    overlay(out, target, now)
                    self.assertTrue(json.loads((target / report_path).read_text())["timing_eligible_at_publish_check"])
                    self.assertFalse((target / ledger_path).exists())

    def test_nov25_return_mapping_reproduces_actual_error_without_retuning(self):
        from opening_baseline import RETURN_MAPPING_VERSION, forecast as opening_forecast

        previous, reference, night, observed = 40122.35, 40324, 38482, 39983.91
        day, prior = "2026-11-25", "2026-11-24"
        payload = opening_forecast({
            "target_session_date": prior,
            "market_context": {"TAIEX": {"status": "PASS", "source_date": prior, "close": previous}},
            "futures": {"TXFR1": {"price": night, "is_live": False, "contract_month": "202612",
                        "status": "COMPLETED_NIGHT_LAST_OBSERVATION",
                        "futures_reference": {"price": reference, "source_date": prior,
                                              "contract_month": "202612", "kind": "prior_settlement"}}},
            "readiness": {"sections": {"tx_completed_night": {"status": "PASS"}}},
        })
        self.assertEqual(payload["forecast_version"], RETURN_MAPPING_VERSION)
        self.assertAlmostEqual(payload["models"][MODEL]["center"], 38289.5613704, places=6)
        self.assertAlmostEqual(payload["models"][MODEL]["return_pct"], -4.567999206, places=8)
        mapped = {**payload, "date": day, "original_ref": "counterfactual-replay"}
        legacy = {**mapped, "forecast_version": "tx-absolute-level-v0", "original_ref": "historical-formal",
                  "models": {**mapped["models"], MODEL: {"center": night}}}
        result = score([legacy], [mapped], lambda date: actual(date, observed), as_of=day)
        old = result["formal"]["windows"]["all"]["models"][MODEL]
        new = result["replay"]["windows"]["all"]["models"][MODEL]
        self.assertAlmostEqual(old["mae"], 1501.91)
        self.assertAlmostEqual(new["mae"], 1694.3486296, places=6)
        self.assertAlmostEqual(new["mae"] - old["mae"], 192.4386296, places=6)
        self.assertAlmostEqual(new["mae_vs_v0"], new["mae"] - 138.44)

    def test_walk_forward_is_chronological_and_excludes_future_and_other_versions(self):
        from opening_baseline import LEGACY_VERSION, RETURN_MAPPING_VERSION

        future = "2026-12-01"
        calls = []
        def loader(day):
            calls.append(day)
            self.assertLessEqual(day, DAY)
            return actual(day, 104)

        mapped = {**forecast(DAY, 103), "forecast_version": RETURN_MAPPING_VERSION}
        prior = forecast(OTHER, 107)
        result = score([forecast(future, 999), mapped, prior], [mapped, prior], loader, as_of=DAY)
        self.assertEqual(calls, [OTHER, DAY, OTHER, DAY])
        for kind in ("formal", "replay"):
            group = result[kind]
            self.assertEqual([row["date"] for row in group["rows"]], [OTHER, DAY])
            self.assertEqual(group["dates"], [DAY])
            self.assertEqual(group["by_forecast_version"][LEGACY_VERSION]["dates"], [OTHER])
            self.assertEqual(group["windows"]["all"]["models"][MODEL]["mae_vs_v0"], -3)
