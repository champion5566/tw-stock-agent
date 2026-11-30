import unittest

from opening_baseline import forecast, futures_reference


class DirectionalTest(unittest.TestCase):
    def test_completed_night_requires_a_same_session_same_contract_reference(self):
        day = "2026-11-23"
        tx = {"price": 39829, "status": "COMPLETED_NIGHT_LAST_OBSERVATION",
              "is_live": False, "contract_month": "202612"}
        ready = {"status": "PASS"}
        bundle = {"target_session_date": day,
                  "market_context": {"TAIEX": {"status": "PASS", "source_date": day, "close": 36811.89}},
                  "futures": {"TXFR1": tx},
                  "readiness": {"sections": {"tx_completed_night": ready}}}
        for reference in (
            {},
            {"price": 40000, "source_date": "2026-11-24", "contract_month": "202612"},
            {"price": 40000, "source_date": day, "contract_month": "202701"},
        ):
            with self.subTest(reference=reference):
                tx["futures_reference"] = reference
                result = forecast(bundle)
                self.assertEqual(result["v1_status"], "MISSING_FUTURES_REFERENCE")
                self.assertEqual(set(result["models"]), {"V0-CARRY"})

        tx["futures_reference"] = {"price": 40000, "source_date": day, "contract_month": "202612"}
        self.assertAlmostEqual(forecast(bundle)["models"]["V1-TX-ZERO-BASIS"]["center"],
                               36811.89 * 39829 / 40000)
        ready["status"] = "STALE"
        self.assertNotIn("V1-TX-ZERO-BASIS", forecast(bundle)["models"])

    def test_taifex_settlement_selects_only_exact_month_and_regular_session(self):
        exact = {"Date": "20261124", "Contract": "TX", "ContractMonth(Week)": "202612",
                 "TradingSession": "一般", "SettlementPrice": "40,324"}
        rows = [{**exact, "Date": "20261125"}, {**exact, "ContractMonth(Week)": "202701"},
                {**exact, "TradingSession": "盤後"}, exact]
        self.assertEqual(futures_reference(rows, "2026-11-24", "202612")["price"], 40324)
        self.assertEqual(futures_reference(rows[:-1], "2026-11-24", "202612"), {})
        self.assertEqual(futures_reference([exact, exact], "2026-11-24", "202612"), {})
