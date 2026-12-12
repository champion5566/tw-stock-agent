"""Read-only entry point shared by interactive repair and scheduled audit."""
import argparse
import json
from pathlib import Path

from execution_supervisor import stop_gate


def session(queue, attempts):
    return stop_gate(queue, attempts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("interactive", "scheduled"), required=True)
    parser.add_argument("--queue", type=Path, default=Path("docs/repair_queue.json"))
    parser.add_argument("--attempts", type=Path)
    args = parser.parse_args()
    queue = json.loads(args.queue.read_text(encoding="utf-8"))
    attempts = json.loads(args.attempts.read_text(encoding="utf-8")) if args.attempts else []
    report = session(queue, attempts)
    print(json.dumps({"mode": args.mode, **report}, indent=2, ensure_ascii=False))
    return 0 if report["stop_allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
