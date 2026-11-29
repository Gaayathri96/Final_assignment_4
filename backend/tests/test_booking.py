"""Booking: 201 on success, 409 SLOT_TAKEN on a second booking for the same/overlapping slot."""
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.exc import IntegrityError

from app.exceptions import SlotTakenError
from app.models import Appointment, Customer
from app.schemas.booking import BookingRequest
from app.services.booking import create_booking
from tests.conftest import IS_POSTGRES, next_weekday

IST = ZoneInfo("Asia/Kolkata")


def slot(day, hhmm: str) -> str:
    return f"{day}T{hhmm}:00+05:30"


def book(client, slug, service_id, start, name="Karthik S", phone="9500012345"):
    return client.post(
        f"/public/{slug}/bookings", json={"service_id": service_id, "start_time": start, "name": name, "phone": phone}
    )


def test_booking_success_returns_201_with_reference(client, physio):
    day = next_weekday(5)  # Saturday
    r = book(client, "sunrise-physio", physio["therapy"]["id"], slot(day, "17:30"))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["booking_id"].startswith(f"APT-{day:%Y%m%d}-")
    assert body["service"] == "Back Pain Therapy"
    assert body["start_time"] == slot(day, "17:30")
    assert body["end_time"] == slot(day, "18:15")
    assert body["status"] == "booked"
    assert body["message"].startswith("Booking confirmed at Sunrise Physio Care, Sat ")
    assert body["message"].endswith("5:30 PM")
    assert body["whatsapp_link"].startswith("https://wa.me/919443012345?text=")


def test_same_slot_twice_returns_409(client, physio):
    day = next_weekday(5)
    sid = physio["consult"]["id"]
    assert book(client, "sunrise-physio", sid, slot(day, "11:00")).status_code == 201
    r = book(client, "sunrise-physio", sid, slot(day, "11:00"), name="Anitha R", phone="9000000001")
    assert r.status_code == 409
    assert r.json() == {"error": "SLOT_TAKEN", "message": "This slot was just booked. Please pick another time."}


def test_overlapping_slot_with_different_start_returns_409(client, physio):
    day = next_weekday(5)
    assert book(client, "sunrise-physio", physio["therapy"]["id"], slot(day, "12:00")).status_code == 201  # 12:00-12:45
    r = book(client, "sunrise-physio", physio["consult"]["id"], slot(day, "12:30"), phone="9000000002")
    assert r.status_code == 409


def test_outside_working_hours_and_off_grid_rejected(client, physio):
    day = next_weekday(5)
    sid = physio["consult"]["id"]
    assert book(client, "sunrise-physio", sid, slot(day, "08:00")).status_code == 422
    assert book(client, "sunrise-physio", sid, slot(day, "18:45")).status_code == 422  # ends 19:15 > close
    assert book(client, "sunrise-physio", sid, slot(day, "11:07")).status_code == 422
    assert book(client, "sunrise-physio", sid, "2020-01-04T11:00:00+05:30").status_code == 422  # past


def test_invalid_phone_rejected(client, physio):
    r = book(client, "sunrise-physio", physio["consult"]["id"], slot(next_weekday(5), "11:00"), phone="12")
    assert r.status_code == 422 and r.json()["error"] == "VALIDATION_ERROR"


def test_cancelled_slot_can_be_booked_again(client, physio):
    day = next_weekday(3)
    sid = physio["consult"]["id"]
    first = book(client, "sunrise-physio", sid, slot(day, "15:00"))
    appt_id = int(first.json()["booking_id"].rsplit("-", 1)[1])
    r = client.patch(f"/appointments/{appt_id}", headers=physio["headers"], json={"status": "cancelled"})
    assert r.status_code == 200
    assert book(client, "sunrise-physio", sid, slot(day, "15:00"), phone="9000000003").status_code == 201
    # re-activating the cancelled one would now double book -> refused
    r = client.patch(f"/appointments/{appt_id}", headers=physio["headers"], json={"status": "booked"})
    assert r.status_code == 409


def test_repeat_customer_reuses_customer_row(client, physio, session_factory):
    day = next_weekday(4)
    sid = physio["consult"]["id"]
    book(client, "sunrise-physio", sid, slot(day, "10:00"), phone="+91 98400 11122")
    book(client, "sunrise-physio", sid, slot(day, "11:00"), phone="09840011122")
    with session_factory() as db:
        assert db.query(Customer).count() == 1


def test_database_unique_index_refuses_duplicate(physio, session_factory):
    """Even bypassing the API checks, the DB itself refuses a 2nd row for the same slot."""
    with session_factory() as db:
        start = datetime.combine(next_weekday(5), datetime.min.time(), tzinfo=IST).replace(hour=10)
        c = Customer(business_id=physio["business"]["id"], name="X", phone="910000000000")
        db.add(c)
        db.flush()
        for _ in range(2):
            db.add(Appointment(business_id=physio["business"]["id"], service_id=physio["consult"]["id"],
                               customer_id=c.id, start_time=start, end_time=start.replace(hour=11)))
        with pytest.raises(IntegrityError):
            db.commit()


@pytest.mark.skipif(not IS_POSTGRES, reason="needs Postgres row locks: set TEST_DATABASE_URL")
def test_concurrent_bookings_only_one_wins(physio, session_factory):
    """10 customers press 'Confirm' on the same slot at the same moment: exactly 1 succeeds."""
    day = next_weekday(5)
    barrier = threading.Barrier(10)
    results: list[str] = []

    def attempt(i: int) -> None:
        req = BookingRequest(service_id=physio["consult"]["id"], start_time=slot(day, "16:00"),
                             name=f"Customer {i}", phone=f"98765432{i:02d}")
        with session_factory() as db:
            barrier.wait()
            try:
                create_booking(db, "sunrise-physio", req)
                results.append("201")
            except SlotTakenError:
                results.append("409")

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == ["201"] + ["409"] * 9
