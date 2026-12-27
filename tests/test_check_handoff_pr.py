from unittest import TestCase

from scripts.check_handoff_pr import paths_from_pages


class HandoffGuardTests(TestCase):
    def test_related_code_and_in_place_handoff_pass(self):
        pages = [[{"filename": "docs/ai-collab/CONTINUITY.md", "status": "modified"},
                  {"filename": "collect_market.py", "status": "modified"}],
                 [{"filename": "docs/ai-collab/NEXT_ACTION.md", "status": "modified"}]]
        self.assertEqual(len(paths_from_pages(pages, 3)), 3)

    def test_protected_file_must_not_disappear_or_be_replaced(self):
        for status in ("removed", "renamed", "added", "copied", None):
            with self.subTest(status=status):
                with self.assertRaisesRegex(ValueError, "Protected handoff"):
                    paths_from_pages([[{"filename": "docs/ai-collab/CONTINUITY.md", "status": status}]], 1)
        with self.assertRaisesRegex(ValueError, "cannot be renamed"):
            paths_from_pages([[{"status": "renamed", "filename": "docs/continuity.md",
                                "previous_filename": "docs/ai-collab/CONTINUITY.md"}]], 1)

    def test_ordinary_rename_preserves_both_paths(self):
        self.assertEqual(paths_from_pages([[{"status": "renamed", "filename": "docs/new.md",
                                          "previous_filename": "docs/old.md"}]], 1),
                         ["docs/new.md", "docs/old.md"])

    def test_incomplete_duplicate_and_malformed_lists_still_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            paths_from_pages([[{"filename": "README.md"}]], 2)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            paths_from_pages([[{"filename": "README.md"}], [{"filename": "README.md"}]], 2)
        with self.assertRaisesRegex(ValueError, "Invalid"):
            paths_from_pages({"bad": []}, 1)
        with self.assertRaisesRegex(ValueError, "previous filename"):
            paths_from_pages([[{"filename": "README.md", "status": "renamed"}]], 1)
