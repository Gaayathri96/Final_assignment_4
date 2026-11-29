"""Booking: lock + validate + save in one transaction.

Double bookings are impossible because:
1. the business row is locked (SELECT ... FOR UPDATE), so bookings for one business are serialised;
2. inside that lock the requested slot is re-checked against working hours and existing bookings
   (this also stops overlapping bookings that start at different times);
3. as the last line of defence the unique index on (business_id, start_time) makes the database
   itself reject a duplicate, which is turned into HTTP 409 SLOT_TAKEN.
"""
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.exceptions import InvalidSlotError, NotFoundError, SlotTakenError
from app.models import Appointment, AppointmentStatus, Business, Customer, Service, User
from app.schemas.booking import BookingRequest
from app.services.slots import Interval, busy_intervals, candidate_slots, opening_windows
from app.timeutil import as_utc, now_utc

logger = logging.getLogger("slotease.booking")


def get_business_by_slug(db: Session, slug: str, lock: bool = False) -> Business:
    stmt = select(Business).where(Business.slug == slug.lower())
    if lock:
        stmt = stmt.with_for_update()
    business = db.scalars(stmt).first()
    if business is None:
        raise NotFoundError("Business")
    return business


def get_active_service(db: Session, business_id: int, service_id: int) -> Service:
    service = db.scalars(
        select(Service).where(
            Service.id == service_id, Service.business_id == business_id, Service.is_active.is_(True)
        )
    ).first()
    if service is None:
        raise NotFoundError("Service")
    return service


def _requested_start(start: datetime, business: Business) -> datetime:
    zone = ZoneInfo(business.timezone)
    if start.tzinfo is None:
        start = start.replace(tzinfo=zone)
    return start.astimezone(zone)


def create_booking(db: Session, slug: str, req: BookingRequest) -> tuple[Appointment, Business]:
    try:
        business = get_business_by_slug(db, slug, lock=True)
        service = get_active_service(db, business.id, req.service_id)

        start_local = _requested_start(req.start_time, business)
        requested = Interval(start_local, start_local + timedelta(minutes=service.duration_min))

        if requested.start <= now_utc():
            raise InvalidSlotError("This time is in the past. Please pick another slot.")
        last_day = (now_utc() + timedelta(days=settings.BOOKING_WINDOW_DAYS)).date()
        if requested.start.date() > last_day:
            raise InvalidSlotError(f"Bookings open only {settings.BOOKING_WINDOW_DAYS} days ahead.")

        candidates = candidate_slots(
            opening_windows(db, business, requested.start.date()),
            service.duration_min,
            settings.SLOT_INTERVAL_MIN,
        )
        if requested not in candidates:
            raise InvalidSlotError("This time is outside working hours. Please pick a listed slot.")

        if busy_intervals(db, business.id, as_utc(requested.start), as_utc(requested.end)):
            raise SlotTakenError()

        customer = db.scalars(
            select(Customer).where(Customer.business_id == business.id, Customer.phone == req.phone)
        ).first()
        if customer is None:
            customer = Customer(business_id=business.id, name=req.name.strip(), phone=req.phone)
            db.add(customer)
        else:
            customer.name = req.name.strip()  # keep the latest name the customer typed

        appt = Appointment(
            business_id=business.id,
            service=service,
            customer=customer,
            start_time=as_utc(requested.start),
            end_time=as_utc(requested.end),
            status=AppointmentStatus.booked.value,
        )
        db.add(appt)
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.info("Duplicate booking rejected by DB unique index: %s at %s", slug, req.start_time)
        raise SlotTakenError() from None
    except Exception:
        db.rollback()
        raise
    db.refresh(appt)
    return appt, business


def owner_email(db: Session, business_id: int) -> str | None:
    return db.scalars(
        select(User.email).where(User.business_id == business_id, User.role == "owner").order_by(User.id)
    ).first()
