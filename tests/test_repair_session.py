import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from report_handoff import repair_session
from scripts.repair_session import session


class SharedRepairSessionTests(TestCase):
    def test_interactive_cli_and_scheduled_caller_share_gate_and_result(self):
        self.assertIs(repair_session, session)
        queue = [{"id": "probe", "stage": "OPEN", "priority": 1}]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "queue.json"
            path.write_text(json.dumps(queue), encoding="utf-8")
            for mode in ("interactive", "scheduled"):
                with self.subTest(mode=mode):
                    run = subprocess.run([sys.executable, "-m", "scripts.repair_session",
                                          "--mode", mode, "--queue", str(path)], capture_output=True, text=True)
                    self.assertEqual(run.returncode, 1)
                    self.assertEqual(json.loads(run.stdout), {"mode": mode, **repair_session(queue, [])})
