import contextlib
import copy
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from report_scenarios import build_report, render_markdown
from scripts.mechanical_facts import inspect, path_for
from scripts.publish_overlay import overlay
from test_report_contract import fixture
from test_pipeline import in_directory


class MechanicalFactsTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source, self.target = root / "out", root / "published"
        self.now, market, cross = fixture("evening")
        self.day = self.now.date().isoformat()
        self.relative = Path("reports") / self.day / "evening.json"
        self.fact_relative = path_for(self.relative)
        self.report = build_report("evening", market, cross=cross, checked_at=self.now)
        self.assertEqual(self.report["readiness"]["sections"]["cutoff"]["status"], "PASS")

    def write(self, report=None):
        path = self.source / self.relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.report if report is None else report))

    def publish(self, report=None, now=None):
        self.write(report)
        with patch("scripts.mechanical_facts.datetime", wraps=datetime) as clock:
            clock.now.return_value = now or self.now
            overlay(self.source, self.target, now or self.now)

    def test_exact_canonical_hash_and_existing_renderer_no_original(self):
        self.publish()
        canonical = (self.target / self.relative).read_bytes()
        report = json.loads(canonical)
        facts = json.loads((self.target / self.fact_relative).read_bytes())
        self.assertTrue(report["mechanical_facts_expected"])
        self.assertEqual(facts["source_sha256"], hashlib.sha256(canonical).hexdigest())
        self.assertEqual(facts["markdown"], render_markdown(report))
        self.assertEqual(facts["kind"], "FACTS_ONLY")
        self.assertEqual(facts["ai_original_status"], "NOT_CERTIFIED")
        self.assertEqual(facts["delivery_ack"], "UNKNOWN")
        self.assertFalse(facts["formal_sample_eligible"])
        self.assertFalse((self.target / "predictions").exists())

    def test_retry_keeps_first_canonical_and_facts(self):
        self.publish()
        before = [(self.target / p).read_bytes() for p in (self.relative, self.fact_relative)]
        retry = copy.deepcopy(self.report)
        retry["warnings"].append("DIFFERENT_SECOND_INPUT")
        self.publish(retry)
        self.assertEqual(before, [(self.target / p).read_bytes() for p in (self.relative, self.fact_relative)])

    def test_existing_legacy_canonical_not_backfilled(self):
        path = self.target / self.relative
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(self.report))
        before = path.read_bytes()
        self.publish()
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse((self.target / self.fact_relative).exists())

    def test_preview_or_late_cannot_create_facts(self):
        preview = copy.deepcopy(self.report)
        preview["execution_kind"] = "CURRENT_TIME_PREVIEW"
        self.publish(preview)
        self.assertFalse((self.target / self.fact_relative).exists())
        (self.target / self.relative).unlink()
        self.publish(now=self.now.replace(hour=23))
        self.assertFalse((self.target / self.fact_relative).exists())
        self.assertFalse(json.loads((self.target / self.relative).read_bytes())["mechanical_facts_expected"])

    def test_renderer_error_keeps_canonical_and_reports_missing(self):
        with (patch("report_scenarios.render_markdown", side_effect=ValueError("synthetic renderer failure")),
              contextlib.redirect_stdout(io.StringIO()) as log):
            self.publish()
        self.assertIn("Mechanical facts failed", log.getvalue())
        self.assertTrue((self.target / self.relative).exists())
        self.assertTrue(json.loads((self.target / self.relative).read_bytes())["mechanical_facts_expected"])
        self.assertFalse((self.target / self.fact_relative).exists())
        # A later retry cannot fabricate an original mechanical artifact.
        self.publish()
        self.assertFalse((self.target / self.fact_relative).exists())

    def test_external_facts_file_is_not_overlayed(self):
        supplied = self.source / self.fact_relative
        supplied.parent.mkdir(parents=True)
        supplied.write_text('{"forged": true}')
        self.publish()
        self.assertNotIn("forged", (self.target / self.fact_relative).read_text())

    def test_audit_readback_detects_missing_tampered_and_separate_commit(self):
        self.publish()
        target = self.target
        report = json.loads((target / self.relative).read_bytes())
        facts = json.loads((target / self.fact_relative).read_bytes())
        timing = {"status": "PASS"}
        def git(*args):
            return subprocess.check_output(["git", "-C", str(target), *args], text=True).strip()
        subprocess.run(["git", "init", "-q", str(target)], check=True)
        subprocess.run(["git", "-C", str(target), "add", "."], check=True)
        subprocess.run(["git", "-C", str(target), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "same commit"], check=True)
        ref = git("rev-parse", "HEAD")
        with in_directory(target):
            self.assertEqual(inspect(ref, self.day, "evening", timing, report)["status"], "PASS")
            self.assertEqual(inspect(ref, self.day, "evening", timing, {})["status"], "NOT_EXPECTED")
            self.assertEqual(inspect(ref, self.day, "evening", {"status": "NOT_DUE"}, {})["status"], "NOT_EXPECTED")
        def commit(message):
            subprocess.run(["git", "-C", str(target), "add", "."], check=True)
            subprocess.run(["git", "-C", str(target), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", message], check=True)
            return git("rev-parse", "HEAD")
        fact_file = target / self.fact_relative
        facts["source_sha256"] = "0" * 64
        fact_file.write_text(json.dumps(facts))
        tampered = commit("tampered")
        with in_directory(target):
            self.assertEqual(inspect(tampered, self.day, "evening", timing, report)["status"], "INVALID")
        facts["source_sha256"] = hashlib.sha256((target / self.relative).read_bytes()).hexdigest()
        fact_file.write_text(json.dumps(facts))
        separate = commit("separate commit")
        with in_directory(target):
            self.assertEqual(inspect(separate, self.day, "evening", timing, report)["status"], "INVALID")
        fact_file.unlink()
        absent = commit("missing")
        with in_directory(target):
            self.assertEqual(inspect(absent, self.day, "evening", timing, report)["status"], "MISSING")
