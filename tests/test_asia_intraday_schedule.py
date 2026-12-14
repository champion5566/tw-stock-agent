from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from collect_asia_intraday import collect, index_preview, regional, scheduled_window
from scripts.publish_overlay import overlay


class AsiaScheduleTests(TestCase):
    def test_topix_fallback_preserves_original_clock_and_declared_delay(self):
        now = datetime.fromisoformat("2026-12-11T09:10+08:00")
        clock = "2026-12-11T10:01:15+09:00"
        naver = {"status": "PASS", "source": "Naver world index quote", "price": 3779.24,
                 "trade_time": clock, "provider_delay_minutes": 15}
        with patch("collect_asia_intraday.japan_quote", return_value={"status": "NO_TIMESTAMP"}), \
                patch("collect_asia_intraday.naver_world", return_value=naver):
            bundle = collect(lambda: now, dict, lambda ticker: {"status": "ERROR", "ticker": ticker},
                             load_index=lambda day: {})
        quote = bundle["markets"]["jp"]["TOPIX"]
        self.assertEqual(quote["status"], "DELAYED_REFERENCE")
        self.assertEqual(quote["regional_selection"]["selection_status"], "DELAYED_REFERENCE")
        self.assertEqual(quote["trade_time"], clock)
        self.assertEqual(quote["provider_delay_minutes"], 15)
        self.assertFalse(quote["is_live"])

    def test_xTai_window_excludes_holidays_and_night(self):
        for stamp, expected in (("2026-12-11T09:00", True), ("2026-12-11T13:30", True),
                                ("2026-12-12T09:00", False), ("2026-12-11T13:40", False),
                                ("2026-12-11T08:25", False), ("2026-12-11T22:15", False)):
            self.assertEqual(scheduled_window(datetime.fromisoformat(stamp + "+08:00")), expected)

    def test_unavailable_yahoo_topix_uses_actual_index_fallback(self):
        now = datetime.fromisoformat("2026-12-11T09:10+08:00")
        def missing():
            raise OSError("MIS unavailable")
        def source(ticker):
            return {"status": "MISSING", "ticker": ticker}
        bundle = collect(lambda: now, missing, source,
                         lambda at: {"status": "PASS", "source": "Naver .TOPX"}, load_index=lambda day: {})
        self.assertEqual(bundle["markets"]["jp"]["TOPIX"]["source"], "Naver .TOPX")
        self.assertEqual(bundle["markets"]["jp"]["TOPIX"]["yahoo_observation"]["ticker"], "^TOPX")
        self.assertEqual(bundle["status"], "PARTIAL")
        future = {"status": "PASS", "price": 1, "latest_bar_at_taipei": "2026-12-11T09:11+08:00"}
        self.assertEqual(regional("^N225", lambda: now, lambda ticker: future)["status"], "FUTURE_TIMESTAMP")

    def test_archive_overlay_preserves_daily_report_paths(self):
        with TemporaryDirectory() as tmp, patch("collect_asia_intraday.collect", return_value={}):
            source, destination = Path(tmp) / "out", Path(tmp) / "snapshots"
            from snapshot_io import write_snapshot
            write_snapshot({}, "2026-12-11", "asia-intraday", source).unlink()
            report = destination / "2026-12-11/morning.json"
            report.parent.mkdir(parents=True)
            report.write_text('{"preserved": true}')
            overlay(source, destination)
            self.assertEqual(report.read_text(), '{"preserved": true}')
            self.assertEqual(len(list(destination.glob("*/observations/asia-intraday/*.json"))), 1)


class TaiwanPreviewTests(TestCase):
    now = datetime.fromisoformat("2026-12-14T09:46:00+08:00")
    quote = dict(source="Yahoo Finance ^TWII", status="PASS", quote_grade="DELAYED_PREVIEW",
                 price=37000, open=36900, trade_time="2026-12-14T09:25:00+08:00")

    def test_mis_503_keeps_partial(self):
        from urllib.error import HTTPError

        def offline():
            raise HTTPError("unused", 503, "unavailable", {}, None)

        result = collect(lambda: self.now, offline, lambda ticker: {"status": "MISSING"},
                         lambda checked: {"status": "MISSING"}, lambda day: self.quote)
        tw = result["markets"]["tw"]
        self.assertEqual(result["errors"][0]["http_status"], 503)
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(tw["TPEX"]["status"], "MISSING")
        self.assertEqual(tw["TAIEX"]["status"], "DELAYED_REFERENCE")
        self.assertEqual(tw["TAIEX"]["freshness"], "STALE")
        self.assertEqual(tw["TAIEX"]["age_seconds"], 1260)
        self.assertFalse(tw["TAIEX"]["is_live"])
        self.assertFalse(tw["TAIEX"]["formal_sample_eligible"])

    def test_bad_fallback_not_substituted(self):
        primary = {"status": "MISSING"}
        for change in (dict(price=None), dict(open=0), dict(source="ETF"),
                       dict(trade_time="2026-12-11T09:25+08:00"),
                       dict(trade_time="2026-12-14T09:47+08:00"), dict(trade_time=None)):
            errors = []
            row = index_preview(primary, lambda: self.now, lambda day: dict(self.quote, **change), errors)
            self.assertIs(row, primary)
            self.assertTrue(errors)

    def test_no_downgrade(self):
        primary = {"status": "PASS"}
        self.assertIs(index_preview(primary, lambda: self.now, self.fail, []), primary)
        newer = dict(status="STALE", price=37001, trade_time="2026-12-14T09:33+08:00")
        self.assertIs(index_preview(newer, lambda: self.now, lambda day: self.quote, []), newer)
