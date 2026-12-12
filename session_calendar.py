"""Use maintained exchange calendars rather than inferring dates from source availability."""
from datetime import datetime
from functools import lru_cache

import exchange_calendars as xcals
import pandas as pd
from exchange_calendars.exchange_calendar_xtai import XTAIExchangeCalendar


# TWSE 2026-10-22 announcement: Taipei shutdown for Typhoon 薔琵.
# https://www.twse.com.tw/staticFiles/news/news/tsecnews/8a8216d6a0fa351b01a1638507940202.pdf
class AuditedTaiwanCalendar(XTAIExchangeCalendar):
    @property
    def adhoc_holidays(self):
        return [*super().adhoc_holidays, pd.Timestamp("2026-10-23")]


@lru_cache(maxsize=4)
def calendar(name):
    return AuditedTaiwanCalendar() if name == "XTAI" else xcals.get_calendar(name)


def completed_session(name, checked_at):
    cal = calendar(name)
    closed = cal.previous_close(pd.Timestamp(checked_at))
    session = closed.tz_convert(cal.tz).date().isoformat()
    return {"date": session, "closed_at": closed.to_pydatetime().isoformat(),
            "calendar": name, "calendar_library_version": xcals.__version__}


def session_close(name, session):
    return calendar(name).session_close(session).to_pydatetime()
