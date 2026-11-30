"""Review immutable forecast records; caller supplies verified actual and timing evidence."""
import json
import sys
from opening_baseline import LEGACY_VERSION, RETURN_MAPPING_VERSION, settle

def review(records):
    rows = []
    seen = set()
    for r in records:
        if not r.get("eligible") or not r.get("original_ref") or not r.get("actual_ref"):
            continue
        day = r["date"]
        if day in seen:
            raise ValueError("duplicate session")
        seen.add(day)
        scores = {k: settle(v["center"], r["actual"], r["previous_close"])
                  for k,v in r["models"].items()}
        rows.append({"date": day, "scores": scores,
                     "forecast_version": r.get("forecast_version", LEGACY_VERSION)})
    rows.sort(key=lambda x:x["date"])
    versions = {row["forecast_version"] for row in rows}
    by_version = {version: paired_metrics([row for row in rows if row["forecast_version"] == version])
                  for version in sorted(versions)}
    active = RETURN_MAPPING_VERSION if RETURN_MAPPING_VERSION in versions else LEGACY_VERSION
    return {"rows": rows, "paired_metrics": by_version.get(active, paired_metrics([])),
            "active_forecast_version": active, "by_forecast_version": by_version}


def paired_metrics(rows):
    metrics = {}
    for n in (5,20):
        window = rows[-n:]
        model_names = sorted({key for row in window for key in row["scores"]})
        baseline = "V0-CARRY" if "V0-CARRY" in model_names else "V0"
        paired = {}
        for key in model_names:
            samples = [row for row in window if key in row["scores"] and baseline in row["scores"]]
            if not samples:
                continue
            n_common = len(samples)
            paired[key] = {
                "n": n_common,
                "dates": [row["date"] for row in samples],
                "mae": sum(row["scores"][key]["absolute_error"] for row in samples) / n_common,
                "bias": sum(row["scores"][key]["signed_error"] for row in samples) / n_common,
                "direction_rate": sum(row["scores"][key]["direction_match"] for row in samples) / n_common,
                "v0_mae_same_dates": sum(row["scores"][baseline]["absolute_error"] for row in samples) / n_common,
            }
        metrics[str(n)] = {"n": len(window), "models": paired}
    return metrics

if __name__ == "__main__":
    with open(sys.argv[1],encoding="utf-8") as f:
        print(json.dumps(review(json.load(f)),indent=2))
