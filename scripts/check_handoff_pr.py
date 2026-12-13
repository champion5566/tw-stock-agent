"""Reject mixed PRs that touch the shared AI handoff files."""
import argparse
import json
import sys

PREFIX = "docs/ai-collab/"
PROTECTED = {PREFIX + "CONTINUITY.md", PREFIX + "NEXT_ACTION.md"}


def mixed_handoff(paths):
    changed = set(paths)
    return bool(PROTECTED.intersection(changed)) and any(not path.startswith(PREFIX) for path in changed)


def paths_from_pages(pages, expected_count):
    if not isinstance(pages, list) or any(not isinstance(page, list) for page in pages):
        raise ValueError("Invalid GitHub PR files response")
    rows = [row for page in pages for row in page]
    if len(rows) != expected_count:
        raise ValueError(f"Incomplete GitHub file list: {len(rows)}/{expected_count}")
    names = set()
    paths = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("filename"), str) or not row["filename"]:
            raise ValueError("Invalid GitHub PR filename")
        name = row["filename"]
        if name in names:
            raise ValueError("Duplicate PR filename")
        names.add(name)
        paths.append(name)
        if row.get("status") == "renamed":
            previous = row.get("previous_filename")
            if not isinstance(previous, str) or not previous:
                raise ValueError("Renamed file lacks previous filename")
            paths.append(previous)
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-count", required=True, type=int)
    args = parser.parse_args()
    try:
        paths = paths_from_pages(json.load(sys.stdin), args.expected_count)
    except (TypeError, ValueError) as exc:
        parser.exit(2, f"::error::無法完整核對 PR 檔案：{exc}\n")
    if mixed_handoff(paths):
        parser.exit(1, "::error::功能 PR 請把交接摘要寫在 PR Description；CONTINUITY.md／NEXT_ACTION.md 請改走獨立純文件 PR。\n")


if __name__ == "__main__":
    main()
