from unittest import TestCase

from scripts.check_handoff_pr import mixed_handoff, paths_from_pages


class HandoffGuardTests(TestCase):
    def test_handoff_only_or_unrelated_changes_pass(self):
        self.assertFalse(mixed_handoff(["docs/ai-collab/NEXT_ACTION.md", "docs/ai-collab/HANDOFF.md"]))
        self.assertFalse(mixed_handoff(["daytrade_flow_in.py", "README.md"]))
        self.assertFalse(mixed_handoff(["docs/ai-collab/drive-mirror-deployment.md", "scripts/drive_mirror_sync.gs"]))

    def test_protected_file_with_any_outside_path_fails(self):
        for file in ("README.md", ".github/workflows/quality-gate.yml", "docs/ai-collaboration/README.md"):
            with self.subTest(file=file):
                self.assertTrue(mixed_handoff(["docs/ai-collab/CONTINUITY.md", file]))

    def test_rename_and_pages_preserve_both_pathnames(self):
        pages = [[{"status": "renamed", "filename": "docs/continuity.md",
                   "previous_filename": "docs/ai-collab/CONTINUITY.md"}], [{"filename": "README.md"}]]
        self.assertTrue(mixed_handoff(paths_from_pages(pages, 2)))
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            paths_from_pages(pages, 3)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            paths_from_pages([[{"filename": "README.md"}], [{"filename": "README.md"}]], 2)
