"""Time helpers. All datetimes are stored in UTC and shown in the business's timezone."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def tz(name: str) -> ZoneInfo:
    return ZoneInfo(name)


def as_utc(dt: datetime) -> datetime:
    """Return an aware UTC datetime. Naive values (SQLite) are assumed to already be UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_local(dt: datetime, tz_name: str) -> datetime:
    return as_utc(dt).astimezone(ZoneInfo(tz_name))


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
