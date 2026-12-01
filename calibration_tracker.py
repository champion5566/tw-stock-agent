"""Rebuild shadow calibration from official outcomes and local provisional observations."""
import argparse
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from intraday_verify import GRADE, atomic_json, read_json, taipei
from quote_quality import positive_price
from stock_metrics import number

V2 = "V2-CROSS-BLEND"
V0 = "V0-CARRY"
INITIAL_LAMBDA = 0.75
BASIS_ALPHA = 2 / 11  # EWMA span of ten sessions.
OFFICIAL_PATHS = {
    ("openapi.twse.com.tw", "/v1/indicesReport/MI_5MINS_HIST"),
    ("www.twse.com.tw", "/rwd/zh/TAIEX/MI_5MINS_HIST"),
}


def official_rows(scoreboard):
    by_day = {}
    # The published formal bucket contains point-in-time originals settled
    # by model_scoreboard. Replay rows never feed persistent calibration.
    for row in scoreboard.get("formal", {}).get("rows", []):
        source = urlparse(row.get("actual_ref") or "")
        if source.scheme != "https" or (source.netloc, source.path) not in OFFICIAL_PATHS:
            continue
        if row.get("evidence_grade") == GRADE or positive_price(row.get("actual")) is None:
            continue
        try:
            day = date.fromisoformat(row["date"]).isoformat()
        except (KeyError, TypeError, ValueError):
            continue
        by_day.setdefault(day, row)
    return dict(sorted(by_day.items()))


def observations_by_date(observations):
    result = {}
    for row in observations:
        if row.get("evidence_grade") != GRADE or row.get("formal_sample_eligible") is not False:
            continue
        try:
            stamp = taipei(row["checked_at_taipei"])
            if stamp.date().isoformat() != row["date"]:
                continue
        except (KeyError, TypeError, ValueError):
            continue
        result.setdefault(row["date"], []).append((stamp, row))
    return {day: [row for _, row in sorted(entries, key=lambda x: x[0])]
            for day, entries in sorted(result.items())}


def settle_ratio(row):
    actual = positive_price(row.get("actual"))
    scores = row.get("scores", {})
    v0_error = number(scores.get(V0, {}).get("signed_error"))
    v2_error = number(scores.get(V2, {}).get("signed_error"))
    if actual is None or v0_error is None or v2_error is None:
        return None
    # Official scoreboard rows store errors rather than centers/previous
    # close. V0-CARRY's center is the locked previous cash close.
    previous = actual + v0_error
    predicted_gap = v2_error - v0_error
    if previous <= 0 or abs(100 * predicted_gap / previous) < 0.3:
        return None
    return -v0_error / predicted_gap


def update_lambda(current, ratio):
    return max(0.45, min(0.95, 0.85 * current + 0.15 * ratio))


def track(scoreboard, observations):
    official = official_rows(scoreboard)
    intraday = observations_by_date(observations)
    shrink = INITIAL_LAMBDA
    lambda_dates = []
    for day, row in official.items():
        ratio = settle_ratio(row)
        if ratio is not None:
            shrink = update_lambda(shrink, ratio)
            lambda_dates.append(day)

    basis = None
    basis_dates = []
    for day in list(official)[-10:]:
        tx = next((value for row in reversed(intraday.get(day, []))
                   if (value := positive_price(row.get("tx_0845_open"))) is not None), None)
        if tx is not None:
            value = tx - float(official[day]["actual"])
            basis = value if basis is None else (1 - BASIS_ALPHA) * basis + BASIS_ALPHA * value
            basis_dates.append(day)

    errors = [number(row.get("scores", {}).get(V2, {}).get("signed_error"))
              for row in list(official.values())[-3:]]
    # For fade, consider the most recent five observed sessions. Within each
    # session only the final eligible midday observation can trigger the guard.
    midday = []
    for day, entries in list(intraday.items())[-5:]:
        row = next((row for row in reversed(entries) if row.get("window") == "midday"), {})
        opening = positive_price(row.get("taiex_open"))
        current = positive_price(row.get("taiex_current"))
        if None not in (opening, current):
            midday.append((day, current < opening))

    # Preview the latest date with a provisional observation outside the
    # official series. Repeated captures never accumulate into the lambda.
    date_for_preview = next((day for day in reversed(intraday)
                             if not official or day > next(reversed(official))), None)
    preview = None
    if date_for_preview is not None:
        row = intraday[date_for_preview][-1]
        predicted = number(row.get("v2_predicted_return_pct"))
        ratio = number(row.get("v2_realized_shrink_ratio"))
        qualified = predicted is not None and abs(predicted) >= 0.3 and ratio is not None
        preview = {"date": date_for_preview, "evidence_grade": GRADE,
                   "realized_opening_basis": number(row.get("realized_opening_basis")),
                   "dynamic_shrink_lambda": update_lambda(shrink, ratio) if qualified else shrink,
                   "lambda_update_applied": qualified}
    return {
        "schema_version": "shadow-calibration-v1", "research_only": True,
        "realized_opening_basis_ewma": basis,
        "basis_provenance": "same-session observed TX 08:45 open minus official TAIEX open",
        "basis_window_sessions": 10, "basis_eligible_dates": basis_dates,
        "dynamic_shrink_lambda": shrink, "lambda_initial": INITIAL_LAMBDA,
        "lambda_official_update_dates": lambda_dates,
        "official_settled_dates": list(official),
        "regime_flags": {
            "CONSECUTIVE_OVERESTIMATE_BIAS": len(errors) == 3 and all(x is not None and x > 100 for x in errors),
            "INTRADAY_FADE_REGIME": len(midday) == 5 and sum(fade for _, fade in midday) >= 4,
        },
        "midday_sample_dates": [day for day, _ in midday],
        "provisional_preview": preview,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scoreboard", type=Path, default=Path("ledger/model_scoreboard.json"))
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    scoreboard = read_json(args.scoreboard)
    # Include minutes as well as latest so an absent TX in a later quote
    # doesn't erase the open and an older rerun can't remove midday evidence.
    observations = (read_json(path) for path in sorted(args.out.glob("????-??-??/intraday-verify-*.json")))
    state = track(scoreboard, observations)
    dest = args.out / "calibration/calibration_state.json"
    atomic_json(dest, state)
    print(dest)


if __name__ == "__main__":
    main()
