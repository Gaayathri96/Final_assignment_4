"""Unit tests for the pure slot calculation + API tests for the slots endpoint."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.services.slots import Interval, compute_free_slots
from tests.conftest import next_weekday

IST = ZoneInfo("Asia/Kolkata")
PAST = datetime(2000, 1, 1, tzinfo=timezone.utc)


def at(h: int, m: int = 0) -> datetime:
    return datetime(2026, 12, 5, h, m, tzinfo=IST)


def starts(slots: list[Interval]) -> list[str]:
    return [s.start.strftime("%H:%M") for s in slots]


def test_slots_fit_inside_working_hours():
    slots = compute_free_slots([Interval(at(10), at(11))], [], 30, 15, PAST)
    assert starts(slots) == ["10:00", "10:15", "10:30"]  # 10:45 would end at 11:15 -> excluded


def test_booked_time_is_removed_including_overlaps():
    busy = [Interval(at(10, 30), at(11, 15))]
    slots = compute_free_slots([Interval(at(10), at(12))], busy, 30, 15, PAST)
    # 10:00 ends exactly at 10:30 (ok); 10:15..11:00 overlap the booking; 11:15 onwards free
    assert starts(slots) == ["10:00", "11:15", "11:30"]


def test_split_shift_and_past_times():
    windows = [Interval(at(10), at(11)), Interval(at(16), at(17))]
    slots = compute_free_slots(windows, [], 60, 30, not_before=at(10, 15))
    assert starts(slots) == ["16:00"]


def test_slots_endpoint_respects_hours_duration_and_bookings(client, physio):
    day = next_weekday(0)  # Monday: default hours 10:00-19:00
    sid = physio["therapy"]["id"]  # 45 min
    r = client.get(f"/public/sunrise-physio/slots?service_id={sid}&date={day}")
    assert r.status_code == 200
    slots = r.json()["slots"]
    assert slots[0].endswith("T10:00:00+05:30")
    assert slots[-1].endswith("T18:15:00+05:30")  # 18:15 + 45 min = 19:00 closing

    booked = slots[0]
    r = client.post(
        "/public/sunrise-physio/bookings",
        json={"service_id": sid, "start_time": booked, "name": "Meena V", "phone": "9840011122"},
    )
    assert r.status_code == 201
    after = client.get(f"/public/sunrise-physio/slots?service_id={sid}&date={day}").json()["slots"]
    for t in ("10:00", "10:15", "10:30"):
        assert f"{day}T{t}:00+05:30" not in after
    assert f"{day}T10:45:00+05:30" in after


def test_closed_day_has_no_slots(client, physio):
    sunday = next_weekday(6)
    r = client.get(f"/public/sunrise-physio/slots?service_id={physio['consult']['id']}&date={sunday}")
    assert r.json()["slots"] == []


def test_working_hours_update_changes_slots(client, physio):
    h = physio["headers"]
    r = client.put(
        "/working-hours",
        headers=h,
        json=[
            {"weekday": 1, "open_time": "09:00", "close_time": "12:00"},
            {"weekday": 1, "open_time": "17:00", "close_time": "20:00"},
        ],
    )
    assert r.status_code == 200 and len(r.json()) == 2
    tue = next_weekday(1)
    slots = client.get(f"/public/sunrise-physio/slots?service_id={physio['consult']['id']}&date={tue}").json()["slots"]
    assert slots[0].endswith("T09:00:00+05:30") and slots[-1].endswith("T19:30:00+05:30")
    assert not any("T13:" in s for s in slots)
    mon = next_weekday(0)  # Monday was not sent -> now closed
    assert client.get(f"/public/sunrise-physio/slots?service_id={physio['consult']['id']}&date={mon}").json()["slots"] == []


def test_overlapping_working_hours_rejected(client, physio):
    r = client.put(
        "/working-hours",
        headers=physio["headers"],
        json=[
            {"weekday": 2, "open_time": "09:00", "close_time": "13:00"},
            {"weekday": 2, "open_time": "12:00", "close_time": "15:00"},
        ],
    )
    assert r.status_code == 422


def test_far_future_date_has_no_slots(client, physio):
    far = (datetime.now() + timedelta(days=90)).date()
    r = client.get(f"/public/sunrise-physio/slots?service_id={physio['consult']['id']}&date={far}")
    assert r.json()["slots"] == []
