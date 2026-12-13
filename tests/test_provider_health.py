import unittest
from provider_health import elapsed, summarize, observations


class HealthTests(unittest.TestCase):
    def test_missing_and_closed_not_zero(self):
        result = summarize([dict(status=s, fallback=None, age_seconds=None)
                            for s in ("UNKNOWN", "MARKET_CLOSED")])
        for key in ("pass_rate", "age_p95_seconds", "fallback_rate"):
            self.assertIsNone(result[key])

    def test_rates(self):
        result = summarize([dict(status="PASS" if n < 10 else "DELAYED",
                                 fallback=n < 3, age_seconds=n) for n in range(20)])
        self.assertEqual((result["pass_rate"], result["age_p95_seconds"], result["fallback_rate"]),
                         (.5, 18, .15))

    def test_no_lookahead(self):
        self.assertIsNone(elapsed("2026-12-11T09:01+08:00", "2026-12-11T09:00+08:00"))
        self.assertEqual(elapsed("2026-12-11T01:00Z", "2026-12-11T09:01+08:00"), 60)

    def test_source_pass_cannot_override_delivery(self):
        report = {"cross_market": {"us": {"VIX": {"status": "PASS"}}},
                  "readiness": {"sections": {"us_intraday": {"items": {"VIX": "DELAYED"}}}}}
        states = {k: s for k, _, s in observations(report, "evening")}
        self.assertEqual(states["VIX"], "DELAYED")
        self.assertEqual(states["TXFR1"], "UNKNOWN")
