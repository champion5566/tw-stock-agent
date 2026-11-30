import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from stock_close_regression import ALL_URL, SYMBOLS, load_official_closes, verify_official_closes
from teacher_audit import audit

DAY = "2026-11-30"


def bundle(first="217.35", second="27.73"):
    return {"target_session_date": DAY, "stocks": {
        code: {"daily_ohlcv": {"status": "PASS", "source_date": DAY,
                               "data": {"date": DAY, "stock_id": code, "close": close}}}
        for code, close in zip(SYMBOLS, (first, second))
    }}


def rows(day="1151130"):
    return [{"Code": code, "Date": day, "ClosingPrice": price}
            for code, price in zip(SYMBOLS, ("217.35", "27.73"))]


def monthly(price):
    return {"stat": "OK", "fields": ["收盤價", "日期"], "data": [[price, "115/11/30"]]}


class StockCloseRegressionTest(unittest.TestCase):
    def test_matching_openapi(self):
        self.assertEqual(verify_official_closes(bundle(), rows())["status"], "PASS")

    def test_wrong_close_returns_exact_difference(self):
        check = verify_official_closes(bundle("208.00"), rows())
        self.assertEqual(check["status"], "FAIL")
        self.assertEqual(check["symbols"]["006208"], {
            "status": "FAIL", "reason": "CLOSE_MISMATCH", "reported": "208.00",
            "official": "217.35", "diff": "9.35", "source_date": DAY,
        })

    def test_threshold_includes_exactly_one_cent(self):
        self.assertEqual(verify_official_closes(bundle("217.34"), rows())["status"], "PASS")

    def test_stale_official_close_cannot_pass(self):
        check = verify_official_closes(bundle(), rows("115/11/27"))
        self.assertEqual(check["status"], "FAIL")
        self.assertEqual(check["symbols"]["006208"]["source_date"], "2026-11-27")
        self.assertIsNone(check["symbols"]["006208"]["diff"])

    def test_missing_or_non_pass_report_cannot_pass(self):
        report = bundle()
        report["stocks"]["006208"]["daily_ohlcv"]["status"] = "PRIOR_SESSION"
        del report["stocks"]["00631L"]
        self.assertEqual(verify_official_closes(report, rows())["status"], "FAIL")

    def test_monthly_payload_uses_named_columns_and_roc_date(self):
        check = verify_official_closes(bundle("1234.50"), {
            "006208": monthly("1,234.50"), "00631L": monthly("27.73"),
        })
        self.assertEqual(check["status"], "PASS")

    def test_fallback_only_for_missing_exact_date(self):
        with patch("stock_close_regression.read_json", side_effect=[rows()[:1], monthly("27.73")]) as read:
            official, sources, errors = load_official_closes(DAY)
        self.assertEqual(read.call_count, 2)
        self.assertEqual(sources["006208"], ALL_URL)
        self.assertIn("date=20261101&stockNo=00631L", sources["00631L"])
        self.assertEqual(errors, {})
        self.assertEqual(verify_official_closes(bundle(), official)["status"], "PASS")

    def test_teacher_uses_latest_published_slot(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            day = root / "reports" / DAY
            day.mkdir(parents=True)
            (day / "morning.json").write_text(json.dumps(bundle("1")))
            (day / "evening.json").write_text(json.dumps(bundle()))
            with patch("stock_close_regression.read_json") as network:
                result = audit([], root, stock_close_loader=lambda _: (rows(), {}, {}))
            network.assert_not_called()
        self.assertEqual(result["stock_close_regression"]["status"], "PASS")
        self.assertEqual(result["stock_close_regression"]["report"], f"reports/{DAY}/evening.json")
