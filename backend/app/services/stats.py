from collections import Counter
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Appointment, Business
from app.services.slots import day_bounds_utc
from app.timeutil import to_local

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
REVENUE_STATUSES = ("booked", "completed")


def appointments_between(db: Session, business: Business, start: date, end_inclusive: date) -> list[Appointment]:
    """All appointments of ONE business whose start falls on [start, end_inclusive] in its timezone."""
    start_utc, _ = day_bounds_utc(start, business.timezone)
    _, end_utc = day_bounds_utc(end_inclusive, business.timezone)
    return list(
        db.scalars(
            select(Appointment)
            .options(joinedload(Appointment.service), joinedload(Appointment.customer))
            .where(
                Appointment.business_id == business.id,
                Appointment.start_time >= start_utc,
                Appointment.start_time < end_utc,
            )
            .order_by(Appointment.start_time)
        ).all()
    )


def summarize(appts: list[Appointment]) -> dict:
    c = Counter(a.status for a in appts)
    revenue = sum(float(a.service.price) for a in appts if a.status in REVENUE_STATUSES)
    return {
        "total": len(appts) - c["cancelled"],
        "booked": c["booked"],
        "completed": c["completed"],
        "no_shows": c["no_show"],
        "cancelled": c["cancelled"],
        "estimated_revenue": round(revenue, 2),
    }


def month_stats(db: Session, business: Business, year: int, month: int) -> dict:
    first = date(year, month, 1)
    next_first = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    appts = appointments_between(db, business, first, next_first - timedelta(days=1))

    active = [a for a in appts if a.status != "cancelled"]
    c = Counter(a.status for a in appts)
    finished = c["completed"] + c["no_show"]
    by_weekday = Counter(WEEKDAYS[to_local(a.start_time, business.timezone).weekday()] for a in active)
    services = Counter(a.service.name for a in active)
    revenue = sum(float(a.service.price) for a in appts if a.status in REVENUE_STATUSES)
    return {
        "month": f"{year:04d}-{month:02d}",
        "total_bookings": len(active),
        "completed": c["completed"],
        "no_shows": c["no_show"],
        "cancelled": c["cancelled"],
        "upcoming": c["booked"],
        # share of finished appointments (completed + no-show) where the customer did not turn up
        "no_show_rate": round(100 * c["no_show"] / finished, 1) if finished else 0.0,
        "revenue_estimate": round(revenue, 2),
        "busiest_day": by_weekday.most_common(1)[0][0] if by_weekday else None,
        "bookings_by_weekday": {d: by_weekday.get(d, 0) for d in WEEKDAYS},
        "top_services": [{"name": n, "bookings": k} for n, k in services.most_common(5)],
    }
