from types import SimpleNamespace
from unittest import TestCase

from shioaji_quotes import delivery_month, snapshot_contract
from opening_baseline import forecast, settle
from model_scoreboard import score


class V1EvidenceTests(TestCase):
    def test_sdk_alias_resolves_only_matching_dated_target(self):
        alias = SimpleNamespace(code="TXFR1", target_code="TXFL6")
        contract = SimpleNamespace(code="TXFL6", delivery_month="2026/12")
        class Futures(dict):
            TXF = {}
        catalog = Futures(TXFL6=contract)
        self.assertIs(snapshot_contract(catalog, alias), contract)
        self.assertEqual(delivery_month(contract), "202612")
        catalog["TXFL6"] = SimpleNamespace(code="TXFA7", delivery_month="2027/01")
        self.assertIs(snapshot_contract(catalog, alias), alias)
        self.assertIsNone(delivery_month(alias))

    def test_november_25_same_day_mapped_error_was_larger(self):
        day = "2026-11-24"
        tx = {"status": "COMPLETED_NIGHT_LAST_OBSERVATION", "is_live": False,
              "price": 38482, "delivery_month": "202612"}
        package = {"target_session_date": day,
                   "market_context": {"TAIEX": {"status": "PASS", "source_date": day, "close": 40122.35}},
                   "readiness": {"sections": {"tx_completed_night": {"status": "PASS"}}},
                   "futures": {"TXFR1": tx}}
        self.assertEqual(forecast(package)["v1_status"], "MISSING_FUTURES_REFERENCE")
        tx["settlement_reference"] = {"status": "PASS", "source_date": day, "delivery_month": "202612",
                                      "price": 40324, "night_price": 38482}
        result = forecast(package)
        self.assertEqual(result["v1_status"], "PASS")
        mapped = result["models"]["V1-TX-ZERO-BASIS"]["center"]
        self.assertAlmostEqual(settle(mapped, 39983.91, 40122.35)["absolute_error"], 1694.3486296)
        self.assertAlmostEqual(settle(38482, 39983.91, 40122.35)["absolute_error"], 1501.91)

    def test_as_of_excludes_future_sessions_before_calling_loader(self):
        seen = []
        score([{"date": "2026-11-26"}, {"date": "2026-11-24"}, {"date": "2026-11-25"}],
              [], lambda day: seen.append(day), as_of="2026-11-25")
        self.assertEqual(seen, ["2026-11-24", "2026-11-25"])
