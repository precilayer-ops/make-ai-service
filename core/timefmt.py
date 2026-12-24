"""India time for the times in a tool result, before the model reads it.

MongoDB stores instants in UTC, and the people asking are in India: a kiosk clock-in at 02:42 UTC was 08:12 for them.
A language model cannot be relied on to add 5:30 itself, so the times are converted here, in code.

A time at midnight (UTC, as a date picker saves a calendar day, or India) is a calendar date and is given as that date.
Only whole values that are an ISO time with no offset or a UTC one are changed; text that mentions a date is left alone.
"""

import re
from datetime import datetime, time, timedelta, timezone
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30), "IST")
_UTC_TIME = re.compile(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?)(?:Z|\+00:00)?$")


def _india(value: str) -> str:
    m = _UTC_TIME.match(value)
    if not m:
        return value
    utc = datetime.fromisoformat(f"{m[1]}T{m[2]}")
    if utc.time() == time():
        return m[1]
    local = utc.replace(tzinfo=timezone.utc).astimezone(IST)
    return local.date().isoformat() if local.time() == time() else local.isoformat(timespec="seconds")


def india_times(obj: Any) -> Any:
    """The same JSON value with every UTC time string in India time (2026-12-23T08:12:18+05:30)."""
    if isinstance(obj, str):
        return _india(obj)
    if isinstance(obj, list):
        return [india_times(v) for v in obj]
    if isinstance(obj, dict):
        return {k: india_times(v) for k, v in obj.items()}
    return obj
