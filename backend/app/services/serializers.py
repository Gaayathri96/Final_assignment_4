from app.models import Appointment, Business
from app.services.notifications import whatsapp_link
from app.timeutil import to_local


def booking_ref(appt: Appointment, business: Business) -> str:
    local = to_local(appt.start_time, business.timezone)
    return f"APT-{local:%Y%m%d}-{appt.id:04d}"


def human_time(appt: Appointment, business: Business) -> str:
    """e.g. 'Sat 10 Oct, 5:30 PM'"""
    local = to_local(appt.start_time, business.timezone)
    hour = local.hour % 12 or 12
    return f"{local:%a} {local.day} {local:%b}, {hour}:{local:%M %p}"


def appointment_out(appt: Appointment, business: Business) -> dict:
    msg = (
        f"Hi {appt.customer.name}, this is {business.name}. Reminder: your {appt.service.name} "
        f"is on {human_time(appt, business)}. Ref {booking_ref(appt, business)}."
    )
    return {
        "id": appt.id,
        "booking_id": booking_ref(appt, business),
        "start_time": to_local(appt.start_time, business.timezone).isoformat(),
        "end_time": to_local(appt.end_time, business.timezone).isoformat(),
        "status": appt.status,
        "service_id": appt.service_id,
        "service": appt.service.name,
        "price": float(appt.service.price),
        "customer_name": appt.customer.name,
        "customer_phone": appt.customer.phone,
        "whatsapp_link": whatsapp_link(appt.customer.phone, msg),
    }
