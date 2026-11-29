"""Public (no login) endpoints used by the customer booking page: slotease.app/{slug}."""
from datetime import date, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Service, WorkingHours
from app.schemas.booking import BookingRequest, BookingResponse, SlotsResponse
from app.schemas.catalog import PublicServiceOut
from app.services.booking import create_booking, get_active_service, get_business_by_slug, owner_email
from app.services.notifications import send_email, whatsapp_link
from app.services.serializers import booking_ref, human_time
from app.services.slots import free_slots_for_day
from app.timeutil import now_utc, to_local

router = APIRouter(prefix="/public", tags=["public booking page"])


@router.get("/{slug}")
def business_profile(slug: str, db: Session = Depends(get_db)) -> dict:
    b = get_business_by_slug(db, slug)
    open_days = sorted(
        set(db.scalars(select(WorkingHours.weekday).where(WorkingHours.business_id == b.id)).all())
    )
    return {
        "name": b.name,
        "slug": b.slug,
        "phone": b.phone,
        "timezone": b.timezone,
        "open_weekdays": open_days,
        "booking_window_days": settings.BOOKING_WINDOW_DAYS,
    }


@router.get("/{slug}/services", response_model=list[PublicServiceOut])
def list_services(slug: str, db: Session = Depends(get_db)) -> list[Service]:
    b = get_business_by_slug(db, slug)
    return list(
        db.scalars(
            select(Service)
            .where(Service.business_id == b.id, Service.is_active.is_(True))
            .order_by(Service.name)
        ).all()
    )


@router.get("/{slug}/slots", response_model=SlotsResponse)
def list_slots(
    slug: str,
    service_id: int = Query(...),
    date_: date = Query(..., alias="date"),
    db: Session = Depends(get_db),
) -> SlotsResponse:
    b = get_business_by_slug(db, slug)
    service = get_active_service(db, b.id, service_id)
    today_local = to_local(now_utc(), b.timezone).date()
    if date_ < today_local or date_ > today_local + timedelta(days=settings.BOOKING_WINDOW_DAYS):
        slots = []
    else:
        slots = free_slots_for_day(db, b, service.duration_min, date_)
    return SlotsResponse(
        business=b.name,
        service_id=service.id,
        date=date_,
        timezone=b.timezone,
        slots=[s.start.isoformat() for s in slots],
    )


@router.post("/{slug}/bookings", response_model=BookingResponse, status_code=201)
def book(
    slug: str, req: BookingRequest, background: BackgroundTasks, db: Session = Depends(get_db)
) -> BookingResponse:
    appt, business = create_booking(db, slug, req)
    when = human_time(appt, business)
    ref = booking_ref(appt, business)
    message = f"Booking confirmed at {business.name}, {when}"

    # 1) e-mail the owner (Resend / SMTP, or just logged when not configured)
    to = owner_email(db, business.id)
    if to:
        background.add_task(
            send_email,
            to,
            f"New booking: {appt.customer.name} - {when}",
            f"{appt.customer.name} (+{appt.customer.phone}) booked {appt.service.name} on {when}.\n"
            f"Reference: {ref}\nDashboard: {settings.FRONTEND_URL}/dashboard",
        )
    # 2) WhatsApp click-to-chat: customer taps it to send the confirmation to the business
    wa = whatsapp_link(
        business.phone,
        f"Hi {business.name}, I booked {appt.service.name} on {when}. Ref {ref}. - {appt.customer.name}",
    )
    return BookingResponse(
        booking_id=ref,
        service=appt.service.name,
        start_time=to_local(appt.start_time, business.timezone).isoformat(),
        end_time=to_local(appt.end_time, business.timezone).isoformat(),
        status=appt.status,
        message=message,
        whatsapp_link=wa,
    )
