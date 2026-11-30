import unittest

from futures_settlement import reference
from opening_baseline import forecast


PREVIOUS = "2026-11-24"
OPENING = "2026-11-25"
V1 = "V1-TX-ZERO-BASIS"


def exchange_row(day, month, session, **fields):
    return {"Date": day.replace("-", ""), "Contract": "TX",
            "ContractMonth(Week)": month, "TradingSession": session, **fields}


class DirectionalTest(unittest.TestCase):
    def setUp(self):
        self.tx = {"price": 38482, "status": "COMPLETED_NIGHT_LAST_OBSERVATION", "is_live": False}
        self.bundle = {
            "target_session_date": PREVIOUS,
            "market_context": {"TAIEX": {"status": "PASS", "source_date": PREVIOUS, "close": 40122.35}},
            "futures": {"TXFR1": self.tx},
            "readiness": {"sections": {"tx_completed_night": {"status": "PASS"}}},
        }
        self.rows = [
            exchange_row(PREVIOUS, "202612", "一般", SettlementPrice="40324", Last="40500"),
            exchange_row(OPENING, "202612", "盤後", Last="38482"),
            exchange_row(OPENING, "202612", "一般", SettlementPrice="38123"),
            exchange_row(PREVIOUS, "202701", "一般", SettlementPrice="40464"),
        ]

    def test_proxy(self):
        self.tx["settlement_reference"] = reference(self.rows, PREVIOUS, OPENING, self.tx)
        self.assertAlmostEqual(forecast(self.bundle)["models"][V1]["center"], 40122.35 * 38482 / 40324)
        self.bundle["readiness"]["sections"]["tx_completed_night"]["status"] = "STALE"
        self.assertNotIn(V1, forecast(self.bundle)["models"])

    def test_missing_or_wrong_date_reference_cannot_emit_v1(self):
        self.assertIn("TX_SAME_CONTRACT_DAY_SETTLEMENT_UNAVAILABLE", forecast(self.bundle)["warnings"])
        self.tx["settlement_reference"] = reference(self.rows, PREVIOUS, OPENING, self.tx)
        self.tx["settlement_reference"]["source_date"] = OPENING
        self.assertNotIn(V1, forecast(self.bundle)["models"])

    def test_resolved_month_matches_only_previous_day_settlement(self):
        self.tx["delivery_month"] = "202612"
        previous_rows = [row for row in self.rows if row["Date"] == "20261124"]
        self.assertEqual(reference(previous_rows, PREVIOUS, OPENING, self.tx)["price"], 40324)
        self.tx["delivery_month"] = "202701"
        self.assertIsNone(reference(self.rows, PREVIOUS, OPENING, self.tx))

    def test_rolling_symbol_with_ambiguous_night_close_is_rejected(self):
        self.rows.append(exchange_row(OPENING, "202701", "盤後", Last="38482"))
        self.assertIsNone(reference(self.rows, PREVIOUS, OPENING, self.tx))
