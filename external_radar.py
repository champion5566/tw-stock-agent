"""Optional research-only reader of one public Taiwan market-history asset.

Upstream contract: https://github.com/xang1234/stock-screener/blob/main/docs/runbooks/market-history.md
Never run upstream code, persist its rows, or publish its candidate list.
"""
import gzip
import http.client
import io
import json
import math
import re
import zlib
from datetime import date, datetime
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

SOURCE = "https://github.com/xang1234/stock-screener/releases/download/market-history-tw-v1/"
HOSTS = {"release-assets.githubusercontent.com", "objects.githubusercontent.com"}
MAX_COMPRESSED = 2 * 1024 * 1024
MAX_JSON = 12 * 1024 * 1024
TOTAL_SECONDS = 8.0
IO_SECONDS = 4.0
PRESET = "vol_break"
DEFINITION = "fbfc233831e9b741"
SCORE = "volume_breakthrough_score"
SYMBOL = re.compile(r"([1-9][0-9]{3})\.(?:TW|TWO)")
MIN_TURNOVER = 30_000_000


class RadarError(ValueError):
    pass


class AssetRedirect(HTTPRedirectHandler):
    max_redirections = 1
    max_repeats = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            target = urlsplit(newurl)
            allowed = (target.scheme == "https" and target.hostname in HOSTS
                       and not target.username and not target.password
                       and target.port in (None, 443))
        except ValueError:
            allowed = False
        if not allowed:
            raise RadarError("UNEXPECTED_REDIRECT")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def asset_url(day):
    if date.fromisoformat(day).isoformat() != day:
        raise ValueError("Use ISO date")
    return SOURCE + f"tw-{day}.json.gz"


def fetch_asset(day):
    """One logical GET, one known GitHub CDN redirect, no retry or credentials."""
    req = Request(asset_url(day), headers={"User-Agent": "tw-stock-agent radar research",
                                           "Accept": "application/octet-stream"})
    deadline = monotonic() + TOTAL_SECONDS
    with build_opener(AssetRedirect()).open(req, timeout=IO_SECONDS) as response:
        chunks, length = [], 0
        while True:
            if monotonic() >= deadline:
                raise RadarError("TIME_BUDGET")
            # read1 returns at most one buffered/raw read; recheck budget each chunk.
            chunk = response.read1(min(65536, MAX_COMPRESSED - length + 1))
            if monotonic() >= deadline:
                raise RadarError("TIME_BUDGET")
            if not chunk:
                break
            length += len(chunk)
            if length > MAX_COMPRESSED:
                raise RadarError("COMPRESSED_BUDGET")
            chunks.append(chunk)
    return b"".join(chunks)


def parse_asset(blob, day, closed, cutoff, started, fetched):
    if not isinstance(blob, bytes) or len(blob) > MAX_COMPRESSED:
        raise RadarError("COMPRESSED_BUDGET")
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
            raw = stream.read(MAX_JSON + 1)
    except (OSError, EOFError, zlib.error) as exc:
        raise RadarError("MALFORMED_ARCHIVE") from exc
    if len(raw) > MAX_JSON:
        raise RadarError("JSON_BUDGET")
    try:
        d = json.loads(raw)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise RadarError("MALFORMED_ARCHIVE") from exc
    if (not isinstance(d, dict) or d.get("schema_version") != "market-history-v1"
            or d.get("market") != "TW"):
        raise RadarError("WRONG_SCHEMA_OR_MARKET")
    if d.get("as_of_date") != day:
        raise RadarError("WRONG_SESSION")
    if d.get("origin") != "live":
        raise RadarError("NOT_LIVE_ORIGIN")
    try:
        published = datetime.fromisoformat(d["published_at"])
        if published.utcoffset() is None:
            raise ValueError
    except (KeyError, TypeError, ValueError) as exc:
        raise RadarError("INVALID_PUBLICATION_TIME") from exc
    if not closed <= published <= started <= fetched:
        raise RadarError("INVALID_CLOCK_ORDER")
    if published > cutoff:
        raise RadarError("LATE_PUBLICATION")

    cols, rows, presets = d.get("columns"), d.get("rows"), d.get("presets")
    if (not isinstance(cols, list) or not 1 <= len(cols) <= 256
            or not all(isinstance(c, str) for c in cols)
            or cols != sorted(set(cols))
            or not {"symbol", SCORE, "volume", "opportunity_state"}.issubset(cols)
            or not isinstance(rows, list) or not 1 <= len(rows) <= 5000
            or not isinstance(presets, dict)):
        raise RadarError("MALFORMED_SCHEMA")
    p = presets.get(PRESET)
    if not isinstance(p, dict) or p.get("definition") != DEFINITION:
        raise RadarError("PRESET_CHANGED")
    matches = p.get("symbols")
    if (not isinstance(matches, list) or not all(isinstance(s, str) for s in matches)
            or matches != sorted(set(matches)) or len(matches) > len(rows)):
        raise RadarError("MALFORMED_PRESET")
    si, vi, mi, oi = (cols.index(c) for c in ("symbol", SCORE, "volume", "opportunity_state"))
    scores = {}
    all_symbols = []
    ordinary_codes = set()
    selected = set(matches)
    for row in rows:
        if not isinstance(row, list) or len(row) != len(cols) or not isinstance(row[si], str):
            raise RadarError("MALFORMED_ROWS")
        symbol, score = row[si], row[vi]
        all_symbols.append(symbol)
        if symbol not in selected:
            continue
        match = SYMBOL.fullmatch(symbol)
        # The evaluated research universe used ordinary four-digit Taiwan codes,
        # the same-day opportunity state, and >=30M TWD upstream average turnover.
        if match is None:
            continue
        code = match.group(1)
        if code in ordinary_codes:
            raise RadarError("AMBIGUOUS_CODE")
        ordinary_codes.add(code)
        turnover, state = row[mi], row[oi]
        if turnover is None or state is None:
            continue
        if (isinstance(turnover, bool) or not isinstance(turnover, (int, float))
                or abs(turnover) > 1e100 or not math.isfinite(turnover) or turnover < 0
                or not isinstance(state, dict)):
            raise RadarError("INVALID_ELIGIBILITY")
        if turnover < MIN_TURNOVER or state.get("as_of_date") != day:
            continue
        if (isinstance(score, bool) or not isinstance(score, (int, float))
                or abs(score) > 1e100 or not math.isfinite(score)):
            raise RadarError("INVALID_MATCH")
        scores[symbol] = score
    if all_symbols != sorted(set(all_symbols)) or not selected.issubset(all_symbols):
        raise RadarError("MALFORMED_SYMBOLS")
    # Existing upstream score ordering only; no new factor, blended score or strategy.
    top = sorted(scores, key=lambda s: (-scores[s], s))[:3]
    return published, [SYMBOL.fullmatch(s).group(1) for s in top]


def radar(day, closed, cutoff, now, clock, read=fetch_asset, retrospective=False):
    out = {"mode": "RESEARCH_ONLY_EXTERNAL_RADAR", "formal_sample_eligible": False,
           "source_url": asset_url(day), "target_session_date": day,
           "requested_at_taipei": now.isoformat(), "published_at": None,
           "fetched_at_taipei": None, "cutoff_taipei": cutoff.isoformat(),
           "retrospective": retrospective, "candidate_codes": [], "status": None}
    if not retrospective and now > cutoff:
        out["status"] = "AFTER_CUTOFF"
        return out
    try:
        blob = read(day)
        fetched = clock()
        out["fetched_at_taipei"] = fetched.isoformat()
        if not retrospective and fetched > cutoff:
            raise RadarError("AFTER_CUTOFF")
        pub, codes = parse_asset(blob, day, closed, cutoff, now, fetched)
        out.update(published_at=pub.isoformat(), candidate_codes=codes,
                   status="RETROSPECTIVE_ONLY" if retrospective else "RESEARCH_ONLY")
    except HTTPError as exc:
        out["status"] = "MISSING" if exc.code == 404 else f"HTTP_{exc.code}"
    except RadarError as exc:
        out["status"] = str(exc)
    except (OSError, URLError, TimeoutError, http.client.HTTPException):
        out["status"] = "FETCH_FAILED"
    return out
