from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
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

    def test_lock_cli_status_for_qualified_incomplete_report(self):
        script = Path(__file__).resolve().parents[1] / "model_scoreboard.py"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            report_path = root / DAY / "morning.json"
            report_path.parent.mkdir()
            report = {"scenario": "morning", "execution_kind": "REPORT",
                      "generated_at_taipei": f"{DAY}T08:30:00+08:00",
                      "readiness": {"sections": {"cutoff": {"status": "PASS"}}},
                      "execution_evidence": {"run_id": "123"},
                      "opening_forecast": forecast()}
            def run(payload):
                report_path.write_text(json.dumps(payload))
                return subprocess.run([sys.executable, str(script), "lock", str(report_path),
                                       "--out", str(root / "out")], capture_output=True, text=True)
            incomplete = dict(report, opening_forecast={"previous_close": 100, "models": {}})
            for payload, code, expected in (
                (dict(incomplete, execution_kind="CURRENT_TIME_PREVIEW"), 0, "NOT_QUALIFIED"),
                (dict(incomplete, generated_at_taipei=f"{DAY}T08:39:00+08:00"), 0, "NOT_QUALIFIED"),
                (incomplete, 2, "MISSING_VALID_FOUR_MODELS"),
            ):
                with self.subTest(expected=expected):
                    result = run(payload)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertEqual(result.stdout.strip(), expected)
                    self.assertFalse((root / "out").exists())
            self.assertEqual((result := run(report)).returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "CREATED")
            self.assertEqual((result := run(report)).returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "EXISTS")

    def test_forecast_includes_model_revision(self):
        from opening_baseline import forecast as opening_forecast

        result = opening_forecast({"target_session_date": OTHER, "market_context": {
            "TAIEX": {"source_date": OTHER, "status": "PASS", "close": 100},
        }})
        self.assertRegex(result["model_revision"], r"^[A-Za-z0-9][A-Za-z0-9._-]+$")

    def test_lock_opening_persists_model_revision(self):
        report = {"scenario": "morning", "execution_kind": "REPORT",
                  "generated_at_taipei": f"{DAY}T08:30:00+08:00",
                  "execution_evidence": {"run_id": "123"},
                  "readiness": {"sections": {"cutoff": {"status": "PASS"}}},
                  "opening_forecast": {**forecast(), "model_revision": "settlement-test-v2"}}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(lock_opening(report, DAY, root), "CREATED")
            path = root / "ledger/opening" / f"{DAY}.json"
            original = path.read_text()
            report["opening_forecast"]["model_revision"] = "another-revision"
            self.assertEqual(lock_opening(report, DAY, root), "EXISTS")
            self.assertEqual(path.read_text(), original)
        record = {"ref": "opening-original", "text": original, "published": f"{DAY}T08:31:00+08:00"}
        self.assertEqual(preopen(record, DAY)["model_revision"], "settlement-test-v2")

    def test_scoreboard_handles_legacy_and_groups_paired_mae_by_revision(self):
        from opening_review import LEGACY_REVISION, review

        version = "settlement-test-v2"
        older = forecast(OTHER, center=102)
        newer = {**forecast(DAY, center=103), "model_revision": version}
        no_v1 = {**forecast("2026-11-26"), "model_revision": version, "models": {BASELINE: {"center": 100}}}
        outcomes = {"2026-11-26": 120, OTHER: 108, DAY: 104}
        records = [newer, older, no_v1]
        result = score(records, [older], lambda day: actual(day, outcomes[day]))
        formal = result["formal"]
        self.assertEqual(formal["total_n"], 3)
        self.assertEqual(formal["active_model_revision"], version)
        self.assertEqual(formal["dates"], ["2026-11-26", DAY])
        legacy = formal["by_model_revision"][LEGACY_REVISION]["windows"]["all"]["models"][MODEL]
        active = formal["windows"]["all"]["models"][MODEL]
        self.assertEqual((legacy["mae"], active["n"], active["mae"], active["mae_vs_v0"]), (6, 1, 1, -3))
        self.assertEqual(result["replay"]["dates"], [OTHER])
        self.assertNotIn(version, result["replay"]["by_model_revision"])
        review_rows = [{**r, "eligible": True, "actual_ref": "TWSE", "actual": outcomes[r["date"]]} for r in records]
        handoff = review(review_rows)
        self.assertEqual(set(handoff["by_model_revision"]), {LEGACY_REVISION, version})
        self.assertEqual(handoff["paired_metrics"]["5"]["models"][MODEL]["v0_mae_same_dates"], 4)
