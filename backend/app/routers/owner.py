"""Owner dashboard endpoints. EVERY query here is filtered by the logged-in user's business_id,
so one business can never read or change another business's data (they get 404 instead)."""
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.exceptions import AppError, NotFoundError, SlotTakenError
from app.models import Appointment, Business, Service, User, WorkingHours
from app.schemas.booking import AppointmentList, AppointmentOut, AppointmentUpdate, StatsResponse
from app.schemas.catalog import ServiceIn, ServiceOut, WorkingHoursIn, WorkingHoursOut
from app.services.serializers import appointment_out
from app.services.stats import appointments_between, month_stats, summarize
from app.timeutil import now_utc, to_local

router = APIRouter(tags=["owner dashboard"])


def current_business(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Business:
    return db.get(Business, user.business_id)


# ---------- services ----------
def _own_service(db: Session, business: Business, service_id: int) -> Service:
    s = db.scalars(select(Service).where(Service.id == service_id, Service.business_id == business.id)).first()
    if s is None:
        raise NotFoundError("Service")
    return s


@router.get("/services", response_model=list[ServiceOut])
def list_services(b: Business = Depends(current_business), db: Session = Depends(get_db)) -> list[Service]:
    return list(db.scalars(select(Service).where(Service.business_id == b.id).order_by(Service.name)).all())


@router.post("/services", response_model=ServiceOut, status_code=201)
def create_service(req: ServiceIn, b: Business = Depends(current_business), db: Session = Depends(get_db)) -> Service:
    s = Service(business_id=b.id, **req.model_dump())
    db.add(s)
    db.commit()
    return s


@router.get("/services/{service_id}", response_model=ServiceOut)
def get_service(service_id: int, b: Business = Depends(current_business), db: Session = Depends(get_db)) -> Service:
    return _own_service(db, b, service_id)


@router.put("/services/{service_id}", response_model=ServiceOut)
def update_service(
    service_id: int, req: ServiceIn, b: Business = Depends(current_business), db: Session = Depends(get_db)
) -> Service:
    s = _own_service(db, b, service_id)
    for k, v in req.model_dump().items():
        setattr(s, k, v)
    db.commit()
    return s


@router.delete("/services/{service_id}", status_code=204)
def delete_service(service_id: int, b: Business = Depends(current_business), db: Session = Depends(get_db)) -> Response:
    s = _own_service(db, b, service_id)
    used = db.scalars(select(Appointment.id).where(Appointment.service_id == s.id)).first()
    if used is None:
        db.delete(s)
    else:
        s.is_active = False  # keep history: hide from booking page instead of deleting
    db.commit()
    return Response(status_code=204)


# ---------- working hours ----------
@router.get("/working-hours", response_model=list[WorkingHoursOut])
def get_hours(b: Business = Depends(current_business), db: Session = Depends(get_db)) -> list[WorkingHours]:
    return list(
        db.scalars(
            select(WorkingHours)
            .where(WorkingHours.business_id == b.id)
            .order_by(WorkingHours.weekday, WorkingHours.open_time)
        ).all()
    )


@router.put("/working-hours", response_model=list[WorkingHoursOut])
def put_hours(
    req: list[WorkingHoursIn], b: Business = Depends(current_business), db: Session = Depends(get_db)
) -> list[WorkingHours]:
    """Replace the whole weekly schedule. A weekday that is not sent is a holiday."""
    by_day: dict[int, list[WorkingHoursIn]] = {}
    for h in req:
        by_day.setdefault(h.weekday, []).append(h)
    for rows in by_day.values():
        rows.sort(key=lambda r: r.open_time)
        for a, c in zip(rows, rows[1:]):
            if c.open_time < a.close_time:
                raise AppError(422, "OVERLAPPING_HOURS", "Two time ranges on the same day overlap")
    db.execute(delete(WorkingHours).where(WorkingHours.business_id == b.id))
    for h in req:
        db.add(WorkingHours(business_id=b.id, **h.model_dump()))
    db.commit()
    return get_hours(b, db)


# ---------- appointments ----------
@router.get("/appointments", response_model=AppointmentList)
def list_appointments(
    date_: date | None = Query(None, alias="date", description="One day (default: today)"),
    start: date | None = Query(None, description="Range start, for the weekly calendar"),
    end: date | None = Query(None, description="Range end (inclusive)"),
    b: Business = Depends(current_business),
    db: Session = Depends(get_db),
) -> AppointmentList:
    if start and end:
        if end < start or (end - start).days > 62:
            raise AppError(422, "BAD_RANGE", "end must be after start and within 62 days")
        lo, hi = start, end
    else:
        lo = hi = date_ or to_local(now_utc(), b.timezone).date()
    appts = appointments_between(db, b, lo, hi)
    return AppointmentList(
        start=lo,
        end=hi,
        timezone=b.timezone,
        summary=summarize(appts),
        appointments=[appointment_out(a, b) for a in appts],
    )


@router.patch("/appointments/{appointment_id}", response_model=AppointmentOut)
def update_appointment(
    appointment_id: int,
    req: AppointmentUpdate,
    b: Business = Depends(current_business),
    db: Session = Depends(get_db),
) -> dict:
    appt = db.scalars(
        select(Appointment)
        .options(joinedload(Appointment.service), joinedload(Appointment.customer))
        .where(Appointment.id == appointment_id, Appointment.business_id == b.id)
    ).first()
    if appt is None:
        raise NotFoundError("Appointment")
    appt.status = req.status
    try:
        db.commit()
    except IntegrityError:  # re-activating a cancelled slot that someone else has since booked
        db.rollback()
        raise SlotTakenError() from None
    return appointment_out(appt, b)


# ---------- stats ----------
@router.get("/stats", response_model=StatsResponse)
def stats(
    month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$", description="YYYY-MM (default: this month)"),
    b: Business = Depends(current_business),
    db: Session = Depends(get_db),
) -> dict:
    if month:
        year, mon = int(month[:4]), int(month[5:])
        if not 1 <= mon <= 12:
            raise AppError(422, "BAD_MONTH", "month must be YYYY-MM")
    else:
        today = to_local(now_utc(), b.timezone).date()
        year, mon = today.year, today.month
    return month_stats(db, b, year, mon)


@router.get("/customers")
def customers(b: Business = Depends(current_business), db: Session = Depends(get_db)) -> list[dict]:
    """Customer history: visits and no-shows per customer (helps spot repeat no-shows)."""
    appts = appointments_between(db, b, date(2000, 1, 1), to_local(now_utc(), b.timezone).date() + timedelta(days=400))
    out: dict[int, dict] = {}
    for a in appts:
        row = out.setdefault(
            a.customer_id,
            {"id": a.customer_id, "name": a.customer.name, "phone": a.customer.phone,
             "bookings": 0, "completed": 0, "no_shows": 0, "last_visit": None},
        )
        row["bookings"] += a.status != "cancelled"
        row["completed"] += a.status == "completed"
        row["no_shows"] += a.status == "no_show"
        row["last_visit"] = to_local(a.start_time, b.timezone).date().isoformat()
    return sorted(out.values(), key=lambda r: r["bookings"], reverse=True)
