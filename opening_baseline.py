"""Uncalibrated opening benchmark; no trading or historical ledger writes."""
import json
import math
import sys


MODEL_REVISION = "tx-day-settlement-sp500-40-30-15-10-5"
CANDIDATE_WEIGHTS = {"TX": .40, "SOX": .30, "KOSPI": .15, "TOPIX": .10, "SP500": .05}


def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def completed_night_price(bundle):
    tx = bundle.get("futures", {}).get("TXFR1", {})
    ready = bundle.get("readiness", {}).get("sections", {}).get("tx_completed_night", {})
    price = tx.get("price")
    if (ready.get("status") == "PASS" and tx.get("status") == "COMPLETED_NIGHT_LAST_OBSERVATION"
            and tx.get("is_live") is False and finite_number(price) and price > 0):
        return price
    return None


def cross_factors(bundle, weights):
    sections = bundle.get("readiness", {}).get("sections", {})
    us = bundle.get("us_regular_close", {})
    cross = bundle.get("cross_market", {})
    factors = {}
    for key in ("SP500", "SOX", "NASDAQ", "TSM_ADR"):
        value = us.get(key, {})
        pct = value.get("change_pct")
        if (key in weights and sections.get("us_regular_close", {}).get("items", {}).get(key) == "PASS"
                and value.get("change_status") == "PASS" and finite_number(pct)):
            factors[key] = pct
    for region, key in (("jp", "TOPIX"), ("kr", "KOSPI")):
        pct = cross.get(region, {}).get(key, {}).get("change_pct")
        if (key in weights and sections.get("asia_open", {}).get("items", {}).get(region + "/" + key) == "PASS"
                and finite_number(pct)):
            factors[key] = pct
    return factors


def blend(close, factors, weights):
    if not factors:
        return None
    total = sum(weights[key] for key in factors)
    ret = sum(weights[key] * value for key, value in factors.items()) / total
    center = close * (1 + ret / 100)
    if not finite_number(center) or center <= 0:
        return None
    return {"center": center, "delta": center - close, "return_pct": ret, "inputs": factors,
            "weights": {key: weights[key] / total for key in factors},
            "formula": "weighted_mean_of_available_returns",
            "limitation": "Heuristic weights; overlapping signals; not calibrated."}


def forecast(bundle):
    date = bundle.get("target_session_date")
    row = bundle.get("market_context", {}).get("TAIEX", {})
    close = row.get("close")
    if (not date or row.get("source_date") != date or row.get("status") != "PASS"
            or isinstance(close, bool) or not isinstance(close, (int, float))
            or not math.isfinite(close) or close <= 0):
        return {"status": "MISSING_VERIFIED_PREVIOUS_CLOSE", "model_revision": MODEL_REVISION,
                "v1_status": "MISSING_VERIFIED_PREVIOUS_CLOSE", "models": {}}
    adr = bundle.get("us_regular_close", {}).get("TSM_ADR", {})
    pct = adr.get("change_pct")
    warnings = []
    if isinstance(pct, (int, float)) and not isinstance(pct, bool) and math.isfinite(pct) and abs(pct) >= 10:
        warnings.append("ADR_EXTREME_RETURN_REQUIRES_INDEPENDENT_CHECK")
    models = {"V0-CARRY": {"center": close, "delta": 0, "return_pct": 0, "formula": "previous_close"}}
    tx = bundle.get("futures", {}).get("TXFR1", {})
    price = completed_night_price(bundle)
    reference = tx.get("settlement_reference") or {}
    denominator = reference.get("price")
    if (price is not None and reference.get("status") == "PASS"
            and reference.get("source_date") == date
            and reference.get("delivery_month")
            and tx.get("delivery_month") in (None, reference["delivery_month"])
            and reference.get("night_price") == price
            and finite_number(denominator) and denominator > 0):
        ratio = price / denominator
        center = close * ratio
        if finite_number(center) and center > 0:
            # Keep the existing result key for report consumers on this branch.
            models["V1-TX-ZERO-BASIS"] = {"center": center, "delta": center - close,
                "return_pct": (ratio - 1) * 100, "formula": "cash_previous_close_times_tx_night_last_over_day_settlement",
                "night_last": price, "settlement_reference": reference,
                "source": tx.get("source"), "trade_time": tx.get("trade_time"),
                "limitation": "One-for-one TX return mapping; basis changes and timing gaps remain."}
    v1_status = ("PASS" if "V1-TX-ZERO-BASIS" in models else
                 "MISSING_COMPLETED_NIGHT_OBSERVATION" if price is None else "MISSING_FUTURES_REFERENCE")
    if v1_status == "MISSING_FUTURES_REFERENCE":
        warnings.append("TX_SAME_CONTRACT_DAY_SETTLEMENT_UNAVAILABLE")
    factors = cross_factors(bundle, CANDIDATE_WEIGHTS)
    if "V1-TX-ZERO-BASIS" in models:
        factors["TX"] = models["V1-TX-ZERO-BASIS"]["return_pct"]
    blended = blend(close, factors, CANDIDATE_WEIGHTS)
    if blended:
        models["V2-CROSS-BLEND"] = blended
    if "V2-CROSS-BLEND" in models:
        raw = models["V2-CROSS-BLEND"]
        ret = raw["return_pct"] * .75
        models["V3-SHRINK-075"] = {"center": close*(1+ret/100),
            "delta": close*ret/100, "return_pct": ret,
            "formula": "0.75 * V2 return", "limitation": "Post-replay candidate; prospective evaluation required."}
    return {"warnings": warnings, "status": "UNCALIBRATED", "previous_session": date,
            "source": row.get("source"), "previous_close": close,
            "model_revision": MODEL_REVISION, "v1_status": v1_status,
            "models": models,
            "interval": None, "confidence": None,
            "formal_sample_eligible": False,
            "note": "Experimental models; consumer must verify target trading day, publication cutoff and original ledger timing."}

def settle(center, actual, previous_close):
    for x in (center, actual, previous_close):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0:
            raise ValueError("invalid index level")
    sign = lambda x: (x > 0) - (x < 0)
    return {"signed_error": center - actual, "absolute_error": abs(center - actual),
            "direction_match": sign(center - previous_close) == sign(actual - previous_close)}

if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(forecast(json.load(f)), ensure_ascii=False, indent=2))
