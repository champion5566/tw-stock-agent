from contextlib import redirect_stdout
from datetime import datetime, timedelta
import gzip
import http.client
import io
import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

import external_radar as ext


DAY = "2026-12-30"
CLOSE = datetime.fromisoformat("2026-12-30T13:30:00+08:00")
CUT = datetime.fromisoformat("2026-12-31T08:38:00+08:00")
NOW = datetime.fromisoformat("2026-12-31T08:30:00+08:00")
FETCH = NOW + timedelta(seconds=1)


def document():
    # Synthetic symbols only; do not store third-party archives or signal outputs.
    return {"schema_version": "market-history-v1", "market": "TW", "as_of_date": DAY,
            "origin": "live", "published_at": "2026-12-30T18:10:20Z",
            "columns": ["opportunity_state", "symbol", "volume", "volume_breakthrough_score"],
            "rows": [[{"as_of_date": DAY}, symbol, 40_000_000, score]
                     for symbol, score in (("9001.TW", 2), ("9002.TWO", 4), ("9003.TW", 1), ("9004.TWO", 4))],
            "presets": {"vol_break": {"definition": ext.DEFINITION,
                       "symbols": ["9001.TW", "9002.TWO", "9003.TW", "9004.TWO"]}}}


def encoded(d):
    return gzip.compress(json.dumps(d).encode())


class RadarTest(unittest.TestCase):
    def run_radar(self, data=None, now=NOW, fetched=FETCH, retired=False, read=None):
        reader = read or Mock(return_value=encoded(document() if data is None else data))
        output = ext.radar(DAY, CLOSE, CUT, now, lambda: fetched, read=reader,
                           retrospective=retired)
        return output, reader

    def test_exact_live_source_order_and_no_data_redistribution(self):
        result, reader = self.run_radar()
        self.assertEqual(result["status"], "RESEARCH_ONLY")
        self.assertEqual(result["candidate_codes"], ["9002", "9004", "9001"])
        self.assertFalse(result["formal_sample_eligible"])
        self.assertEqual(result["target_session_date"], DAY)
        self.assertEqual(result["source_url"], ext.SOURCE + "tw-2026-12-30.json.gz")
        self.assertEqual(result["fetched_at_taipei"], FETCH.isoformat())
        self.assertEqual(result["published_at"], "2026-12-30T18:10:20+00:00")
        self.assertNotIn("rows", result)
        self.assertNotIn("scores", result)
        reader.assert_called_once_with(DAY)

    def test_missing_does_not_retry_or_use_previous_day(self):
        for error, state in [
            (HTTPError("ignored", 404, "not found", None, None), "MISSING"),
            (URLError("failure"), "FETCH_FAILED"),
            (http.client.IncompleteRead(b"partial"), "FETCH_FAILED"),
            (HTTPError("ignored", 503, "unavailable", None, None), "HTTP_503"),
        ]:
            with self.subTest(state=state):
                read = Mock(side_effect=error)
                result, _ = self.run_radar(read=read)
                self.assertEqual(result["status"], state)
                self.assertEqual(result["candidate_codes"], [])
                read.assert_called_once_with(DAY)

    def test_other_session_wrong_schema_origin_future_and_late(self):
        cases = [
            ({"as_of_date": "2026-12-29"}, "WRONG_SESSION"),
            ({"as_of_date": "2026-12-31"}, "WRONG_SESSION"),
            ({"market": "US"}, "WRONG_SCHEMA_OR_MARKET"),
            ({"schema_version": "v2"}, "WRONG_SCHEMA_OR_MARKET"),
            ({"origin": "artifact"}, "NOT_LIVE_ORIGIN"),
            ({"published_at": "2026-12-30T12:00:00+08:00"}, "INVALID_CLOCK_ORDER"),
            ({"published_at": "2026-12-31T08:31:00+08:00"}, "INVALID_CLOCK_ORDER"),
            ({"published_at": "2026-12-30"}, "INVALID_PUBLICATION_TIME"),
        ]
        for changes, expected in cases:
            with self.subTest(changes=changes):
                result, _ = self.run_radar({**document(), **changes})
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["candidate_codes"], [])
        # Retrospective reads can validate declared publication but may never
        # present a late asset as an eligible prior-day recommendation.
        late = datetime.fromisoformat("2027-01-02T15:00:00+08:00")
        d = {**document(), "published_at": "2026-12-31T09:00:00+08:00"}
        result, _ = self.run_radar(d, now=late, fetched=late, retired=True)
        self.assertEqual(result["status"], "LATE_PUBLICATION")

    def test_fetch_after_deadline_and_retrospective_never_formal(self):
        later = CUT + timedelta(seconds=1)
        result, reader = self.run_radar(now=later, fetched=later)
        self.assertEqual(result["status"], "AFTER_CUTOFF")
        reader.assert_not_called()
        result, _ = self.run_radar(fetched=later)
        self.assertEqual(result["status"], "AFTER_CUTOFF")
        self.assertEqual(result["candidate_codes"], [])
        result, reader = self.run_radar(now=later, fetched=later, retired=True)
        self.assertEqual(result["status"], "RETROSPECTIVE_ONLY")
        self.assertTrue(result["retrospective"])
        self.assertFalse(result["formal_sample_eligible"])
        reader.assert_called_once_with(DAY)

    def test_malformed_schema_preset_and_rows(self):
        cases = []
        d = document()
        d["presets"]["vol_break"]["definition"] = "different"
        cases.append((d, "PRESET_CHANGED"))
        d = document()
        d["presets"]["vol_break"]["symbols"].append("9004.TWO")
        cases.append((d, "MALFORMED_PRESET"))
        d = document()
        d["rows"][1][3] = float("nan")
        cases.append((d, "INVALID_MATCH"))
        d = document()
        d["rows"].pop(0)
        cases.append((d, "MALFORMED_PRESET"))
        d = document()
        d["rows"][0] = ["9001.TW"]
        cases.append((d, "MALFORMED_ROWS"))
        for data, expected in cases:
            result, _ = self.run_radar(data)
            self.assertEqual(result["status"], expected)
            self.assertEqual(result["candidate_codes"], [])

    def test_exact_research_universe_eligibility(self):
        d = document()
        # Exclude nonordinary symbols and rows with stale opportunity date or
        # insufficient turnover, regardless of scores.
        d["rows"].extend([[{"as_of_date": DAY}, "0099.TW", 80_000_000, 100],
                          [{"as_of_date": "2026-12-29"}, "9005.TW", 80_000_000, 100],
                          [{"as_of_date": DAY}, "9006.TWO", 29_999_999, 100],
                          [{"as_of_date": DAY}, "9007.TW", 30_000_000, 10],
                          [{"as_of_date": DAY}, "90088.TW", 80_000_000, 100]])
        d["rows"].sort(key=lambda row: row[1])
        d["presets"]["vol_break"]["symbols"] = [row[1] for row in d["rows"]]
        result, _ = self.run_radar(d)
        self.assertEqual(result["candidate_codes"], ["9007", "9002", "9004"])
        d["rows"][1][2] = "not numeric"
        result, _ = self.run_radar(d)
        self.assertEqual(result["status"], "INVALID_ELIGIBILITY")

    def test_ambiguous_cross_exchange_ordinary_code(self):
        d = document()
        d["rows"].append([{"as_of_date": DAY}, "9001.TWO", 40_000_000, 3])
        d["rows"].sort(key=lambda row: row[1])
        d["presets"]["vol_break"]["symbols"] = [row[1] for row in d["rows"]]
        result, _ = self.run_radar(d)
        self.assertEqual(result["status"], "AMBIGUOUS_CODE")
        self.assertEqual(result["candidate_codes"], [])

    def test_byte_budget(self):
        for raw, expected in [(b"not a gzip", "MALFORMED_ARCHIVE"),
                              (b"x" * (ext.MAX_COMPRESSED + 1), "COMPRESSED_BUDGET"),
                              (gzip.compress(b"x" * (ext.MAX_JSON + 1)), "JSON_BUDGET")]:
            result, _ = self.run_radar(read=Mock(return_value=raw))
            self.assertEqual(result["status"], expected)
            self.assertEqual(result["candidate_codes"], [])

    def test_fetch_budget_and_redirect(self):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read1.side_effect = [b"a" * 9, b""]
        opener = Mock()
        opener.open.return_value = response
        with patch.object(ext, "build_opener", return_value=opener), patch.object(ext, "MAX_COMPRESSED", 8):
            with self.assertRaisesRegex(ext.RadarError, "COMPRESSED_BUDGET"):
                ext.fetch_asset(DAY)
        opener.open.assert_called_once()
        req = opener.open.call_args.args[0]
        self.assertEqual(req.full_url, ext.asset_url(DAY))
        with patch.object(ext, "build_opener", return_value=opener), patch.object(ext, "monotonic", side_effect=[0, 9]):
            with self.assertRaisesRegex(ext.RadarError, "TIME_BUDGET"):
                ext.fetch_asset(DAY)
        for url in ("https://example.invalid/file", "https://release-assets.githubusercontent.com:bad/file"):
            with self.assertRaisesRegex(ext.RadarError, "UNEXPECTED_REDIRECT"):
                ext.AssetRedirect().redirect_request(None, None, 302, "", {}, url)


class RadarCLI(unittest.TestCase):
    def test_calendar_selected_12_31_and_stdout_only(self):
        import adhoc_briefing as adhoc
        weekend = datetime.fromisoformat("2027-01-02T16:00:00+08:00")
        result = {"candidate_codes": [], "status": "MISSING"}
        with patch.object(adhoc, "datetime", wraps=datetime) as clock, \
             patch.object(adhoc, "radar", return_value=result) as radar, \
             patch.object(adhoc, "atomic_json") as writes, \
             patch.object(adhoc, "snapshot_reader") as snapshot, \
             patch.object(adhoc, "collect_us") as us, \
             patch.object(adhoc, "finmind") as finmind, \
             patch("sys.argv", ["adhoc_briefing.py", "--radar"]), redirect_stdout(io.StringIO()) as stdout:
            clock.now.return_value = weekend
            adhoc.main()
        self.assertEqual(json.loads(stdout.getvalue()), result)
        args = radar.call_args.args
        self.assertEqual(args[0], "2026-12-31")
        self.assertEqual(args[2].isoformat(), "2027-01-04T08:38:00+08:00")
        self.assertFalse(radar.call_args.kwargs["retrospective"])
        for mock in (writes, snapshot, us, finmind):
            mock.assert_not_called()

    def test_cli_explicit_date_retrospective(self):
        import adhoc_briefing as adhoc
        weekend = datetime.fromisoformat("2027-01-02T16:00:00+08:00")
        with patch.object(adhoc, "datetime", wraps=datetime) as clock, \
             patch.object(adhoc, "radar", return_value={}) as radar, \
             patch("sys.argv", ["adhoc_briefing.py", "--radar", "--radar-date", DAY]), redirect_stdout(io.StringIO()):
            clock.now.return_value = weekend
            adhoc.main()
        self.assertEqual(radar.call_args.args[0], DAY)
        self.assertEqual(radar.call_args.args[2].isoformat(), CUT.isoformat())
        self.assertTrue(radar.call_args.kwargs["retrospective"])
