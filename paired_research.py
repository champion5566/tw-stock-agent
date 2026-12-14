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


def archived_morning(ref, row):
    """Use only the report reachable at original publication, never today's replacement."""
    from model_scoreboard import published
    from report_handoff import original

    day = row["date"]
    commit, path = row["original_ref"].split(":", 1)
    if path not in (f"ledger/opening/{day}.json", f"predictions/{day}/morning.md"):
        return None
    record = original(ref, path)
    if not record or record["ref"] != row["original_ref"]:
        return None
    status, bundle = published(commit, day, "morning")
    if status["status"] == "PASS" and bundle.get("scenario") == "morning":
        return bundle.get("opening_forecast")


def input_cohorts(rows, load):
    """Split settled formal observations by actual V2 inputs and normalized weights."""
    groups, excluded = defaultdict(list), {}
    for row in sorted(rows, key=lambda r: r["date"]):
        day, rev = row["date"], row.get("model_revision")
        if not rev or rev == "legacy-unversioned":
            excluded[day] = "UNVERSIONED"
            continue
        try:
            forecast = load(row)
            if not forecast or forecast.get("model_revision") != rev:
                excluded[day] = "SOURCE_OR_REVISION_MISMATCH"
                continue
            models = forecast["models"]
            v2 = models["V2-CROSS-BLEND"]
            weights, inputs = v2["weights"], v2["inputs"]
            if (not isinstance(weights, dict) or not isinstance(inputs, dict)
                    or weights.keys() != inputs.keys()
                    or not all(type(x) in (int, float) and math.isfinite(x)
                               for x in (*weights.values(), *inputs.values()))
                    or not all(w > 0 for w in weights.values()) or not math.isclose(sum(weights.values()), 1)):
                excluded[day] = "INVALID_INPUTS"
                continue
            scores = row["scores"]
            if (not {BASELINE, "V2-CROSS-BLEND"} <= scores.keys()
                    or any(not valid(s) or not math.isclose(models[k]["center"] - row["actual"],
                                                            s["signed_error"], abs_tol=1e-6, rel_tol=0)
                           for k, s in scores.items())):
                excluded[day] = "SCORE_MISMATCH"
                continue
            groups[rev, tuple(sorted(weights.items()))].append(row)
        except (KeyError, TypeError, ValueError, AttributeError):
            excluded[day] = "INCOMPLETE_EVIDENCE"
    return {"excluded": excluded, "groups": [
        {"model_revision": rev, "weights": dict(weights),
         "models": {key: paired(sample, key) for key in sorted(MODELS)}}
        for (rev, weights), sample in groups.items()]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="origin/data/snapshots")
    args = parser.parse_args()
    ref = git("rev-parse", "--verify", "--end-of-options", args.ref + "^{commit}")
    board = json.loads(git("show", ref + ":ledger/model_scoreboard.json"))
    stats = review(board)
    cohorts = input_cohorts(board["formal"]["rows"], lambda row: archived_morning(ref, row))
    print(json.dumps(dict(revision=ref, as_of=board["date"], unit="TAIEX points",
                          status="UNVERIFIED", formal_by_inputs=cohorts, **stats), indent=2, allow_nan=False))
