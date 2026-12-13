"""python paired_research.py > /tmp/RESEARCH_EVIDENCE.json (settled sample diagnostics only)."""
import argparse
import json
import math
from collections import defaultdict
from datetime import date
from statistics import mean, median

from model_scoreboard import BASELINE, MODELS
from report_handoff import git


def rank(values, q):
    return sorted(values)[math.ceil(len(values)*q)-1]


def valid(score):
    if not isinstance(score, dict) or not isinstance(score.get("direction_match"), bool):
        return False
    error, absolute = score.get("signed_error"), score.get("absolute_error")
    return (all(type(v) in (int, float) and math.isfinite(v) for v in (error, absolute))
            and math.isclose(abs(error), absolute))


def historical_coverage(errors, q):
    # Descriptive expanding-window test. Estimate each radius before observing that day.
    hits = [value <= rank(errors[:i], q) for i, value in enumerate(errors) if i >= 20]
    return {"n": len(hits), "rate": mean(hits) if hits else None}


def paired(rows, key):
    sample = [r for r in rows if valid(r["scores"].get(key)) and valid(r["scores"].get(BASELINE))]
    result = dict(n=len(sample), settled_n=len(rows), dates=[r["date"] for r in sample],
                  missing_dates=[r["date"] for r in rows if r not in sample],
                  status="INSUFFICIENT_SAMPLE" if len(sample) < 20 else "UNVERIFIED")
    if not sample:
        return result
    scores = [r["scores"][key] for r in sample]
    errors = [s["absolute_error"] for s in scores]
    base = [r["scores"][BASELINE]["absolute_error"] for r in sample]
    return dict(result, mae=mean(errors), median_ae=median(errors), paired_v0_mae=mean(base),
                rmse=math.sqrt(mean(x*x for x in errors)), p90_ae=rank(errors, .9),
                bias=mean(s["signed_error"] for s in scores),
                direction_rate=mean(s["direction_match"] for s in scores),
                mae_vs_v0=mean(a-b for a, b in zip(errors, base)),
                expanding_coverage={str(q): historical_coverage(errors, q) for q in (.5, .8)})


def review(board):
    result = {}
    for kind in ("formal", "replay"):
        seen = set()
        groups = defaultdict(list)
        for row in sorted(board[kind]["rows"], key=lambda r: r["date"]):
            day = date.fromisoformat(row["date"])
            if day in seen or day > date.fromisoformat(board["date"]):
                raise ValueError("Duplicate or future settlement")
            if not row["actual_ref"].startswith("https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?"):
                raise ValueError("Unsupported opening source")
            seen.add(day)
            groups[row.get("model_revision") or "legacy-unversioned"].append(row)
        result[kind] = {rev: {label: {key: paired(window, key) for key in sorted(MODELS)}
                              for label, window in (("5", rows[-5:]), ("20", rows[-20:]), ("all", rows))}
                        for rev, rows in groups.items()}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="origin/data/snapshots")
    args = parser.parse_args()
    ref = git("rev-parse", "--verify", "--end-of-options", args.ref + "^{commit}")
    board = json.loads(git("show", ref + ":ledger/model_scoreboard.json"))
    print(json.dumps(dict(revision=ref, as_of=board["date"], unit="TAIEX points",
                          status="UNVERIFIED", **review(board)), indent=2, allow_nan=False))
