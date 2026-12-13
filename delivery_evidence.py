"""Compare private, independently exported platform receipts with DAILY_HEALTH rows."""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def check(row, receipts, now):
    result = dict(date=row["date"], slot=row["slot"], delivery_ack="UNKNOWN")
    fields = ("run_id", "report_sha", "original_sha", "original_blob")
    if (row.get("package") != "ON_TIME" or not re.fullmatch(r"[1-9]\d*", str(row.get("run_id")))
            or any(not re.fullmatch("[0-9a-f]{40}", str(row.get(k))) for k in fields[1:])):
        return dict(result, evidence="INCOMPLETE_REPORT")
    candidates = [r for r in receipts if isinstance(r, dict)
                  and all(row.get(k) == r.get(k) for k in ("date", "slot", *fields))]
    if len(candidates) != 1:
        return dict(result, evidence="AMBIGUOUS" if candidates else "NO_MATCH")
    receipt = candidates[0]
    digest = receipt.get("receipt_sha256")
    if (receipt.get("source") != "PLATFORM_RECEIPT" or receipt.get("event") != "DELIVERED"
            or not re.fullmatch("[0-9a-f]{64}", str(digest))
            or sum(isinstance(r, dict) and r.get("receipt_sha256") == digest for r in receipts) != 1):
        return dict(result, evidence="UNSUPPORTED_OR_REUSED")
    try:
        published = datetime.fromisoformat(row["published"])
        received = datetime.fromisoformat(receipt["delivered_at"])
        if published.tzinfo is None or received.tzinfo is None or not published <= received <= now:
            raise ValueError
    except (KeyError, ValueError, TypeError):
        return dict(result, evidence="INVALID_TIME")
    # A matching local record alone cannot authenticate the upstream delivery service.
    return dict(result, evidence="MATCHED_PENDING_AUTHENTICATION")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("health", type=Path)
    parser.add_argument("--receipts", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.health.read_text(encoding="utf-8"))["rows"]
    receipts = json.loads(args.receipts.read_text(encoding="utf-8")) if args.receipts else []
    if not isinstance(receipts, list):
        parser.error("Expected a private list of platform receipts")
    now = datetime.now(timezone.utc)
    print(json.dumps([check(row, receipts, now) for row in rows], indent=2))
