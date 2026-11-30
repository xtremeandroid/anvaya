from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def now() -> datetime:
    """Single source of 'now': naive India time, whatever the container's TZ."""
    return datetime.now(IST).replace(tzinfo=None)
