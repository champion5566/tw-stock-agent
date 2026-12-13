"""Read Base A stdout as JSON on stdin. Preserve matching, groups and assumption labels."""
from decimal import Decimal
import json
import sys


def sensitivity(data):
    base = Decimal(str(data["cost_bps_assumption"]))
    if base != Decimal("52.1"):
        raise ValueError("Review changed Base A assumptions before comparison")
    results = []
    for group in data["matched_groups"]:
        for arm in ("candidates", "controls"):
            stats = group[arm]
            n = stats["n"]
            value = stats.get("median_open_to_close_net_pct")
            if type(n) is not int or n < 0 or (n and type(value) not in (int, float)):
                raise ValueError("Invalid sample")
            net = Decimal(str(value)) if n else None
            if n and not net.is_finite():
                raise ValueError("Invalid return")
            # Constant costs translate the median by the same percentage-point offset.
            scenarios = {cost: float(net + (base-Decimal(cost))/100) if n else None
                         for cost in ("32.1", "52.1", "72.1", "102.1")}
            results.append(dict(trade_date=group["trade_date"], industry=group["industry"],
                                cohort=group["cohort"], arm=arm, n=n,
                                median_open_close_net_pct_by_bps=scenarios))
    return dict(data_revision=data["data_revision"], status="UNVERIFIED", costs="ASSUMPTION",
                limitation="Rounded daily medians only. No intraday trigger or fill evidence.",
                matched_groups=len(data["matched_groups"]), rows=results)


if __name__ == "__main__":
    print(json.dumps(sensitivity(json.load(sys.stdin)), ensure_ascii=False, indent=2, allow_nan=False))
