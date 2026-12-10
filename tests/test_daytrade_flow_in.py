from datetime import date, timedelta
import unittest

from daytrade_flow_in import (
    INSTITUTIONAL, PRICE, STOCK_INFO, by_session, industry_for, run_screen, screen_stock,
)
from session_calendar import calendar


TRADE_DATE = date(2026, 12, 10)
CALENDAR = calendar("XTAI")
SESSIONS = [
    s.date().isoformat()
    for s in CALENDAR.sessions_in_range(TRADE_DATE - timedelta(days=90), "2026-12-09")[-23:]
]


def bars(symbol="2330", **latest):
    rows = [{"date": day, "stock_id": symbol, "open": 100, "close": 100,
             "max": 102, "min": 99, "Trading_money": 500_000_000,
             "Trading_Volume": 2_000_000} for day in SESSIONS]
    rows[-1].update(latest)
    return {row["date"]: row for row in rows}


def institutions(positive_days=(), symbol="2330"):
    return {day: {
        "date": day, "stock_id": symbol,
        "Foreign_Investor_buy": 10, "Foreign_Investor_sell": 10,
        "Foreign_Dealer_Self_buy": 0, "Foreign_Dealer_Self_sell": 0,
        "Investment_Trust_buy": 20 if day in positive_days else 10, "Investment_Trust_sell": 10,
        "Dealer_self_buy": 10, "Dealer_self_sell": 10,
        "Dealer_Hedging_buy": 0, "Dealer_Hedging_sell": 0,
        "Dealer_buy": 0, "Dealer_sell": 0,
    } for day in SESSIONS[-2:]}


def info(symbol, category="半導體業", day="2026-12-10"):
    return {"stock_id": symbol, "industry_category": category, "type": "twse", "date": day}


class FlowInRulesTests(unittest.TestCase):
    def test_liquidity_or_at_exact_lots_or_turnover_and_five_day_amplitude(self):
        self.assertTrue(screen_stock(SESSIONS, bars(), {})["checks"]["liquidity"])
        shares = bars(Trading_money=None, Trading_Volume=3_000_000)
        result = screen_stock(SESSIONS, shares, {})
        self.assertTrue(result["checks"]["liquidity"])
        self.assertTrue(result["checks"]["amplitude"])
        self.assertEqual(result["metrics"]["average_amplitude_pct"], 3)
        low = bars(Trading_money=499_999_999, Trading_Volume=2_999_999)
        self.assertFalse(screen_stock(SESSIONS, low, {})["checks"]["liquidity"])

    def test_volume_and_red_can_match_twenty_day_average_only(self):
        data = bars(close=101, Trading_Volume=3_000_000)
        for day in SESSIONS[-6:-1]:
            data[day]["Trading_Volume"] = 4_000_000
        result = screen_stock(SESSIONS, data, {})
        self.assertTrue(result["checks"]["flow_in"])
        self.assertEqual(result["flow_evidence"]["volume_up_days"], SESSIONS[-1:])

    def test_needs_a_red_candle_as_well_as_higher_volume(self):
        self.assertFalse(screen_stock(SESSIONS, bars(Trading_Volume=3_000_000),
                                      institutions())["checks"]["flow_in"])

    def test_same_institutional_category_needed_on_two_exact_days(self):
        buying = institutions(SESSIONS[-2:])
        self.assertEqual(screen_stock(SESSIONS, bars(), buying)["flow_evidence"]["consecutive_net_buyers"],
                         ["trust_net_shares"])
        del buying[SESSIONS[-2]]
        result = screen_stock(SESSIONS, bars(), buying)
        self.assertIsNone(result["checks"]["flow_in"])
        self.assertEqual(result["flow_evidence"]["consecutive_net_buyers"], [])

    def test_conflicting_dealer_totals_do_not_count_as_buying(self):
        data = institutions()
        for row in data.values():
            row.update(Dealer_self_buy=20, Dealer_sell=20)
        result = screen_stock(SESSIONS, bars(), data)
        self.assertIsNone(result["checks"]["flow_in"])
        self.assertEqual(result["flow_evidence"]["consecutive_net_buyers"], [])

    def test_missing_intermediate_session_is_not_filled(self):
        data = bars()
        del data[SESSIONS[-3]]
        result = screen_stock(SESSIONS, data, {})
        self.assertIsNone(result["metrics"]["average_amplitude_pct"])
        self.assertIn("AMPLITUDE_UNVERIFIED", result["data_gaps"])

    def test_large_gains_and_upper_wick_flag_without_excluding(self):
        for inputs, reason in [
            ({"close": 109.5, "max": 109.5, "min": 99}, "LARGE_CLOSE_GAIN"),
            ({"close": 101, "max": 105, "min": 99, "Trading_Volume": 4_000_000},
             "EXCEPTIONAL_VOLUME_UPPER_WICK"),
        ]:
            with self.subTest(reason=reason):
                result = screen_stock(SESSIONS, bars(**inputs), institutions(SESSIONS[-2:]))
                self.assertTrue(all(result["checks"].values()))
                self.assertEqual(result["risk_flags"], ["HIGH_OVERNIGHT_SELL_RISK"])
                self.assertEqual(result["risk_reasons"], [reason])


class FinMindScreenTests(unittest.TestCase):
    def test_indexer_excludes_future_wrong_symbol_and_conflicting_dates(self):
        data = bars()
        date_key = SESSIONS[-1]
        row = data[date_key]
        indexed = by_session([*data.values(), {**row, "date": "2026-12-10"},
                              {**row, "stock_id": "2454"}, {**row, "close": 110}], "2330", SESSIONS)
        self.assertEqual(set(indexed), set(SESSIONS[:-1]))

    def test_dated_specific_classification_and_ambiguity(self):
        self.assertEqual(industry_for([info("2330"), info("2330", "電子工業")],
                                      "2330", TRADE_DATE.isoformat())["name"], "半導體業")
        self.assertIsNone(industry_for([info("2330", day="2026-12-11")],
                                       "2330", TRADE_DATE.isoformat()))
        self.assertIsNone(industry_for([info("2330"), info("2330", "其他電子業")],
                                       "2330", TRADE_DATE.isoformat()))

    def test_finmind_uses_previous_session_groups_members_and_labels_singletons(self):
        calls = []
        def fetch(dataset, symbol, start, end):
            calls.append((dataset, symbol, start, end))
            if dataset == STOCK_INFO:
                return [info("2330"), info("2454"), info("1101", "水泥工業")]
            if dataset == PRICE:
                return list(bars(symbol).values())
            return list(institutions(SESSIONS[-2:], symbol).values())

        result = run_screen(["2454", "2330", "1101", "6488", "2330"], TRADE_DATE, fetch=fetch)
        group = result["candidate_groups"]["半導體業"]
        self.assertEqual(group["members"], ["2330", "2454"])
        self.assertEqual(group["status"], "DATA_GAP")
        self.assertIn("DISPOSITION_UNVERIFIED", group["data_gaps"])
        self.assertIn("FULL_DELIVERY_UNVERIFIED", group["data_gaps"])
        self.assertEqual(result["securities"]["2330"]["status"], "PROVISIONAL_CANDIDATE")
        self.assertEqual(result["securities"]["1101"]["status"], "SINGLETON")
        unknown = result["securities"]["6488"]
        self.assertEqual(unknown["status"], "DATA_GAP")
        self.assertIn("INDUSTRY_UNVERIFIED", unknown["data_gaps"])
        self.assertEqual([c[3] for c in calls if c[0] != STOCK_INFO], ["2026-12-09"] * 8)
        self.assertIn((INSTITUTIONAL, "2330", "2026-12-08", "2026-12-09"), calls)

    def test_finmind_error_is_research_data_gap_and_does_not_echo_credentials(self):
        def fetch(dataset, symbol, start, end):
            if dataset == STOCK_INFO:
                return [info(symbol)]
            raise OSError("private-token-example")

        result = run_screen(["2330"], TRADE_DATE, fetch=fetch)
        self.assertEqual(result["provider_errors"]["2330"][PRICE], "OSError")
        self.assertNotIn("private-token-example", str(result))
        self.assertEqual(result["securities"]["2330"]["status"], "DATA_GAP")
        self.assertEqual(result["candidate_groups"], {})
