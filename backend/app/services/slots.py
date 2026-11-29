"""Slot calculation: working hours minus already-booked time, respecting service duration."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Appointment, AppointmentStatus, Business, WorkingHours
from app.timeutil import as_utc, now_utc


@dataclass(frozen=True)
class Interval:
    start: datetime  # aware
    end: datetime  # aware

    def overlaps(self, other: "Interval") -> bool:
        return self.start < other.end and other.start < self.end


def day_bounds_utc(day: date, tz_name: str) -> tuple[datetime, datetime]:
    zone = ZoneInfo(tz_name)
    start = datetime.combine(day, time.min, tzinfo=zone)
    end = start + timedelta(days=1)
    return as_utc(start), as_utc(end)


def busy_intervals(db: Session, business_id: int, start_utc: datetime, end_utc: datetime) -> list[Interval]:
    """Non-cancelled appointments of this business that overlap [start_utc, end_utc)."""
    rows = db.execute(
        select(Appointment.start_time, Appointment.end_time).where(
            Appointment.business_id == business_id,
            Appointment.status != AppointmentStatus.cancelled.value,
            Appointment.start_time < end_utc,
            Appointment.end_time > start_utc,
        )
    ).all()
    return [Interval(as_utc(s), as_utc(e)) for s, e in rows]


def opening_windows(db: Session, business: Business, day: date) -> list[Interval]:
    zone = ZoneInfo(business.timezone)
    hours = db.scalars(
        select(WorkingHours)
        .where(WorkingHours.business_id == business.id, WorkingHours.weekday == day.weekday())
        .order_by(WorkingHours.open_time)
    ).all()
    return [
        Interval(
            datetime.combine(day, h.open_time, tzinfo=zone),
            datetime.combine(day, h.close_time, tzinfo=zone),
        )
        for h in hours
    ]


def candidate_slots(windows: list[Interval], duration_min: int, step_min: int) -> list[Interval]:
    """Every start time on the step grid where the whole service fits inside a window."""
    duration = timedelta(minutes=duration_min)
    step = timedelta(minutes=step_min)
    out: list[Interval] = []
    for w in windows:
        t = w.start
        while t + duration <= w.end:
            out.append(Interval(t, t + duration))
            t += step
    return out


def compute_free_slots(
    windows: list[Interval],
    busy: list[Interval],
    duration_min: int,
    step_min: int,
    not_before: datetime,
) -> list[Interval]:
    """Pure function (easy to unit test): candidates that are in the future and overlap no booking."""
    return [
        c
        for c in candidate_slots(windows, duration_min, step_min)
        if c.start > not_before and not any(c.overlaps(b) for b in busy)
    ]


def free_slots_for_day(db: Session, business: Business, duration_min: int, day: date) -> list[Interval]:
    windows = opening_windows(db, business, day)
    if not windows:
        return []
    start_utc, end_utc = day_bounds_utc(day, business.timezone)
    busy = busy_intervals(db, business.id, start_utc, end_utc)
    return compute_free_slots(windows, busy, duration_min, settings.SLOT_INTERVAL_MIN, now_utc())
