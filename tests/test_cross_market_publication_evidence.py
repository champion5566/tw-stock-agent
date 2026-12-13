import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import yaml

import report_scenarios
from scripts.publish_overlay import overlay
from test_report_contract import fixture


class CrossMarketPublicationEvidenceTests(TestCase):
    def test_workflow_explicitly_excludes_preview_and_can_build_after_failure(self):
        workflow = yaml.safe_load(Path(".github/workflows/cross-market.yml").read_text())
        steps = {step.get("name", ""): step for step in workflow["jobs"]["quote-verification"]["steps"]}
        build = steps["Build small report consumer artifact with section-level readiness"]["if"]
        validation = steps["Require report bundle before publishing"]["if"]
        publish = steps["Publish versioned data snapshot"]["if"]
        self.assertIn("!cancelled()", build)
        self.assertIn("!cancelled()", validation)
        self.assertIn("!cancelled()", publish)
        self.assertIn("env.PREPARATION_KIND != 'PREVIEW'", publish)
        self.assertIn("steps.bundle.outcome == 'success'", publish)
        self.assertIn("steps.preparation.outputs.collect == 'true'", publish)

    def test_failed_cross_collector_still_builds_and_archives_partial_bundle(self):
        checked, market, _ = fixture("morning")
        day = checked.date().isoformat()
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "out"
            target = Path(tmp) / "published"
            (source / day).mkdir(parents=True)
            (source / day / "morning.json").write_text(json.dumps(market))
            failure = subprocess.run([sys.executable, "-c", "raise SystemExit(17)"])
            self.assertEqual(failure.returncode, 17)
            self.assertFalse((source / day / "cross-morning.json").exists())
            cmd = ["report_scenarios", "--scenario", "morning", "--market-root", str(source),
                   "--output-root", str(source)]
            with patch.object(sys, "argv", cmd), patch.object(report_scenarios, "datetime",
                                                              wraps=report_scenarios.datetime) as clock:
                clock.now.return_value = checked
                with contextlib.redirect_stdout(io.StringIO()):
                    report_scenarios.main()
            relative = Path("reports") / day / "morning.json"
            report = json.loads((source / relative).read_text())
            self.assertEqual(report["status"], "DATA_PARTIAL")
            self.assertIn("market/morning", report["input_fingerprints"])
            self.assertNotIn("current/cross-morning", report["input_fingerprints"])
            (target / relative).parent.mkdir(parents=True)
            (target / relative).write_text('{"keep":true}')
            overlay(source, target, now=checked)
            self.assertEqual(json.loads((target / relative).read_text()), {"keep": True})
            observations = list((target / relative.parent / "publication-observations/morning").glob("*.json"))
            self.assertEqual(json.loads(observations[0].read_text())["status"], "DATA_PARTIAL")
