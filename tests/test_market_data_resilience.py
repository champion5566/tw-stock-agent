from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.parse import parse_qs

from futures_settlement import dated_rows, resolve
from intraday_verify import GRADE, collect_taiex, load_prediction, verify
from regional_quotes import select_regional
from shioaji_quotes import taiex_index_snapshot


DAY = "2026-12-02"
PREVIOUS = "2026-12-01"
NOW = datetime.fromisoformat(DAY + "T10:11:00+08:00")
TX = {"price": 42279, "delivery_month": "202612"}
HEADER = "交易日期,契約,到期月份(週別),收盤價,結算價,交易時段\n"
GOOD = "2026/12/01,TX,202612,41530,41536,一般\n"
BAD = ("2026/11/30,TX,202612,41250,41250,一般\n"
       "2026/12/01,TX,202701,41699,41699,一般\n"
       "2026/12/01,TX,202612,41130,41130,盤後\n"
       "2026/12/01,MTX,202612,41500,41500,一般\n")


class SettlementFallbackTests(unittest.TestCase):
    def test_official_dated_csv_is_requested_and_only_exact_day_row_qualifies(self):
        with patch("urllib.request.urlopen", return_value=BytesIO((HEADER + BAD + GOOD).encode("cp950"))) as fetch:
            result, evidence = resolve([], PREVIOUS, DAY, TX)
        request = fetch.call_args.args[0]
        query = parse_qs(request.data.decode())
        self.assertEqual(query["queryStartDate"], ["2026/12/01"])
        self.assertEqual(query["queryEndDate"], query["queryStartDate"])
        self.assertEqual(query["commodity_id"], ["TX"])
        self.assertEqual(result["price"], 41536)
        self.assertEqual(evidence["provenance"], "TAIFEX_DATED_CSV")

        with patch("urllib.request.urlopen", return_value=BytesIO((HEADER + BAD).encode("cp950"))):
            result, evidence = resolve([], PREVIOUS, DAY, TX)
        self.assertIsNone(result)
        self.assertEqual(evidence["status"], "MISSING")

    def test_openapi_wins_without_a_download(self):
        with patch("urllib.request.urlopen", return_value=BytesIO((HEADER + GOOD).encode())):
            rows = dated_rows(PREVIOUS)
        loader = Mock(side_effect=AssertionError("CSV must not be fetched"))
        result, evidence = resolve(rows, PREVIOUS, DAY, TX, loader)
        self.assertEqual(result["price"], 41536)
        self.assertEqual(evidence["provenance"], "TAIFEX_OPENAPI")
        loader.assert_not_called()

    def test_csv_respects_openapi_night_contract_evidence(self):
        with patch("urllib.request.urlopen", return_value=BytesIO((HEADER + GOOD).encode())):
            dated = dated_rows(PREVIOUS)
        night = {"Contract": "TX", "Date": "20261202", "TradingSession": "盤後",
                 "ContractMonth(Week)": "202612", "Last": "42279"}
        loader = Mock(return_value=dated)
        result, evidence = resolve([night], PREVIOUS, DAY, {"price": 42279}, loader)
        self.assertEqual(result["contract_match"], "unique_exchange_night_close")
        self.assertEqual(evidence["provenance"], "TAIFEX_DATED_CSV")
        loader.reset_mock()
        result, evidence = resolve([{**night, "Last": "42278"}], PREVIOUS, DAY, TX, loader)
        self.assertIsNone(result)
        self.assertEqual(evidence["reason"], "UNVERIFIED_CONTRACT_MONTH")
        loader.assert_not_called()


def index_quote(source, clock, **fields):
    return {"source": source, "status": "PASS", "trade_time": f"{DAY}T{clock}+08:00",
            "open": 42200, "price": 42000} | fields


class IntradayFallbackTests(unittest.TestCase):
    def mis_failure(self):
        return Mock(side_effect=HTTPError("https://mis.twse.com.tw", 502, "Bad Gateway", None, None))

    def test_same_session_broker_is_preferred_to_yahoo_after_502(self):
        broker = index_quote("Shioaji_TAIEX", "10:10:00")
        yahoo = Mock()
        live = collect_taiex(self.mis_failure(), lambda: broker, yahoo, lambda: NOW)
        self.assertEqual(live["quotes"]["TAIEX"], broker)
        self.assertEqual(live["taiex_attempts"][0]["status"], "HTTP_502")
        yahoo.assert_not_called()

    def test_shioaji_snapshot_reads_only_taiex_contract_and_logs_out(self):
        contract = SimpleNamespace(code="001")
        api = Mock()
        api.Contracts.Indexs.TSE = SimpleNamespace(TSE001=contract)
        stamp = int(NOW.replace(tzinfo=timezone.utc).timestamp()) * 10**9
        api.snapshots.return_value = [
            SimpleNamespace(code="999", open=1, close=1, ts=stamp),
            SimpleNamespace(code="001", open=42200, close=42000, ts=stamp)]
        with patch.dict("os.environ", {"SHIOAJI_API_KEY": "test", "SHIOAJI_SECRET_KEY": "test"}):
            result = taiex_index_snapshot(sdk=SimpleNamespace(Shioaji=Mock(return_value=api)))
        api.snapshots.assert_called_once_with([contract])
        api.logout.assert_called_once()
        self.assertEqual(result["open"], 42200)
        self.assertEqual(result["price"], 42000)
        self.assertEqual(result["trade_time"], NOW.isoformat())

    def test_yahoo_preview_scores_three_models_from_read_only_markdown(self):
        yahoo = index_quote("Yahoo Finance ^TWII", "09:49:00", quote_grade="DELAYED_PREVIEW")
        broker = index_quote("Shioaji_TAIEX", "10:10:00", trade_time=PREVIOUS + "T10:10:00+08:00")
        live = collect_taiex(self.mis_failure(), lambda: broker, lambda day: yahoo, lambda: NOW)
        with TemporaryDirectory() as directory:
            root = Path(directory)
            markdown = root / "predictions" / DAY / "morning.md"
            markdown.parent.mkdir(parents=True)
            data = {"previous_close": 41500, "models": {
                "V0-CARRY": {"center": 41500}, "V2-CROSS-BLEND": {"center": 42700},
                "V3-SHRINK-075": {"center": 42300}}}
            body = "OPEN-20261202-AM\n[PREDICTION_LEDGER]\n" + json.dumps(data)
            markdown.write_text(body, encoding="utf-8")
            result = verify(load_prediction(root, DAY), live, NOW, "adhoc_preview")
            self.assertEqual(result["status"], GRADE)
            self.assertEqual(result["source_kind"], "MORNING_MARKDOWN_FALLBACK")
            self.assertFalse(result["formal_sample_eligible"])
            self.assertEqual([r["signed_error"] for r in result["scores"].values()], [-700, 500, 100])
            self.assertEqual(result["taiex_evidence"]["quote_grade"], "DELAYED_PREVIEW")
            self.assertEqual(result["taiex_evidence"]["age_seconds"], 1320)
            self.assertEqual(markdown.read_text(encoding="utf-8"), body)
            self.assertFalse((root / "ledger").exists())

    def test_yahoo_without_same_session_open_and_last_is_rejected(self):
        for fields in ({"open": None}, {"price": None}, {"trade_time": PREVIOUS + "T10:01:00+08:00"}):
            with self.subTest(fields=fields):
                quote = index_quote("Yahoo Finance ^TWII", "10:01:00", quote_grade="DELAYED_PREVIEW", **fields)
                result = collect_taiex(self.mis_failure(), dict, lambda day: quote, lambda: NOW)
                self.assertNotIn("TAIEX", result["quotes"])
                self.assertFalse(result["taiex_attempts"][-1]["accepted"])


class RegionalDiagnosticsTests(unittest.TestCase):
    def test_preserves_provider_status_and_selects_freshest_delayed_price(self):
        checked = datetime.fromisoformat(DAY + "T08:28:00+08:00")
        primary = index_quote("Yahoo JP", "08:12:00", status="STALE")
        naver = index_quote("Naver", "08:13:02")
        fallback = index_quote("yfinance", "08:13:00")
        selected = select_regional(primary, fallback, checked, naver=naver)
        self.assertEqual(selected["source"], "Naver")
        self.assertEqual(selected["status"], "DELAYED_REFERENCE")
        evidence = selected["regional_selection"]["candidates"]
        self.assertEqual({item["source"]: (item["source_status"], item["delivery_freshness_pass"])
                          for item in evidence},
                         {"Yahoo JP": ("STALE", False), "Naver": ("PASS", False), "yfinance": ("PASS", False)})
        fallback["trade_time"] = DAY + "T08:25:00+08:00"
        primary["trade_time"] = DAY + "T08:27:00+08:00"
        selected = select_regional(primary, fallback, checked, naver=naver)
        self.assertEqual(selected["source"], "yfinance")
        self.assertTrue(selected["regional_selection"]["selected_qualified_through_delivery"])
        self.assertTrue(selected["regional_selection"]["candidates"][0]["delivery_freshness_pass"])
