from datetime import datetime


def now() -> datetime:
    """Single source of 'now' (naive local time)."""
    return datetime.now()
