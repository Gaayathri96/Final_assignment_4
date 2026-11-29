"""Auth, tenant isolation (Business A can never see or change Business B), dashboard and stats."""
from tests.conftest import next_weekday


def _book(client, slug, sid, day, hhmm, name, phone):
    r = client.post(f"/public/{slug}/bookings",
                    json={"service_id": sid, "start_time": f"{day}T{hhmm}:00+05:30", "name": name, "phone": phone})
    assert r.status_code == 201, r.text
    return int(r.json()["booking_id"].rsplit("-", 1)[1])


def test_register_login_me_and_password_is_hashed(client, session_factory):
    r = client.post("/auth/register", json={"business_name": "Glow Studio", "phone": "9123456780",
                                            "email": "Glow@Example.com", "password": "secret123"})
    assert r.status_code == 201
    assert r.json()["business"]["slug"] == "glow-studio"
    assert client.post("/auth/login", json={"email": "glow@example.com", "password": "wrong-pass"}).status_code == 401
    r = client.post("/auth/login", json={"email": "glow@example.com", "password": "secret123"})
    token = r.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["business"]["name"] == "Glow Studio"

    from app.models import User
    with session_factory() as db:
        h = db.query(User).one().password_hash
        assert h.startswith("$2b$") and "secret123" not in h


def test_duplicate_email_and_slug(client, physio):
    r = client.post("/auth/register", json={"business_name": "X", "slug": "sunrise-physio", "phone": "9123456780",
                                            "email": "new@x.in", "password": "secret123"})
    assert r.status_code in (409, 422)
    r = client.post("/auth/register", json={"business_name": "Xyz", "phone": "9123456780",
                                            "email": "owner@sunrisephysio.in", "password": "secret123"})
    assert r.status_code == 409


def test_owner_endpoints_require_login(client):
    for path in ("/appointments", "/services", "/working-hours", "/stats"):
        assert client.get(path).status_code == 401
    assert client.get("/appointments", headers={"Authorization": "Bearer forged.token.value"}).status_code == 401


def test_business_a_cannot_read_or_change_business_b(client, physio, salon):
    day = next_weekday(5)
    b_appt = _book(client, "lotus-salon", salon["cut"]["id"], day, "11:00", "Divya P", "9600011111")
    a = physio["headers"]

    # A's lists never include B's data
    assert client.get(f"/appointments?date={day}", headers=a).json()["appointments"] == []
    assert [s["name"] for s in client.get("/services", headers=a).json()] == ["Back Pain Therapy", "Consultation"]
    assert client.get("/customers", headers=a).json() == []

    # A cannot touch B's appointment or service by guessing IDs -> 404, and nothing changes
    assert client.patch(f"/appointments/{b_appt}", headers=a, json={"status": "no_show"}).status_code == 404
    assert client.get(f"/services/{salon['cut']['id']}", headers=a).status_code == 404
    assert client.put(f"/services/{salon['cut']['id']}", headers=a,
                      json={"name": "Hacked", "duration_min": 5, "price": 0}).status_code == 404
    assert client.delete(f"/services/{salon['cut']['id']}", headers=a).status_code == 404
    b_view = client.get(f"/appointments?date={day}", headers=salon["headers"]).json()["appointments"]
    assert b_view[0]["status"] == "booked"
    assert client.get(f"/services/{salon['cut']['id']}", headers=salon["headers"]).json()["name"] == "Hair Spa"

    # A cannot book B's service through A's booking page
    r = client.post("/public/sunrise-physio/bookings", json={"service_id": salon["cut"]["id"],
                    "start_time": f"{day}T12:00:00+05:30", "name": "Zara", "phone": "9600011112"})
    assert r.status_code == 404

    # The same time at two different businesses is NOT a conflict
    _book(client, "sunrise-physio", physio["consult"]["id"], day, "11:00", "Ravi", "9600011113")


def test_dashboard_day_view_status_updates_and_stats(client, salon):
    h = salon["headers"]
    spa = salon["cut"]["id"]
    facial = client.post("/services", headers=h, json={"name": "Facial", "duration_min": 30, "price": 650}).json()["id"]
    day = next_weekday(5)
    ids = [
        _book(client, "lotus-salon", spa, day, "10:00", "Priya R", "9811111111"),
        _book(client, "lotus-salon", facial, day, "11:00", "Arun K", "9822222222"),
        _book(client, "lotus-salon", facial, day, "17:30", "Karthik S", "9833333333"),
    ]
    client.patch(f"/appointments/{ids[0]}", headers=h, json={"status": "completed"})
    client.patch(f"/appointments/{ids[1]}", headers=h, json={"status": "no_show"})

    day_view = client.get(f"/appointments?date={day}", headers=h).json()
    assert [a["customer_name"] for a in day_view["appointments"]] == ["Priya R", "Arun K", "Karthik S"]
    assert [a["status"] for a in day_view["appointments"]] == ["completed", "no_show", "booked"]
    assert day_view["summary"] == {"total": 3, "booked": 1, "completed": 1, "no_shows": 1, "cancelled": 0,
                                   "estimated_revenue": 1550.0}

    week = client.get(f"/appointments?start={day}&end={day}", headers=h).json()
    assert len(week["appointments"]) == 3

    stats = client.get(f"/stats?month={day:%Y-%m}", headers=h).json()
    assert stats["total_bookings"] == 3
    assert stats["no_shows"] == 1 and stats["no_show_rate"] == 50.0
    assert stats["busiest_day"] == "Saturday"
    assert stats["revenue_estimate"] == 1550.0

    assert client.patch(f"/appointments/{ids[2]}", headers=h, json={"status": "done"}).status_code == 422


def test_service_crud_and_soft_delete(client, salon):
    h = salon["headers"]
    s = client.post("/services", headers=h, json={"name": "Beard Trim", "duration_min": 15, "price": 150}).json()
    r = client.put(f"/services/{s['id']}", headers=h, json={"name": "Beard Trim", "duration_min": 20, "price": 180})
    assert r.json()["duration_min"] == 20
    assert client.delete(f"/services/{s['id']}", headers=h).status_code == 204
    assert client.get(f"/services/{s['id']}", headers=h).status_code == 404
    # a service with bookings is hidden, not deleted
    _book(client, "lotus-salon", salon["cut"]["id"], next_weekday(2), "10:00", "Sam", "9844444444")
    client.delete(f"/services/{salon['cut']['id']}", headers=h)
    assert client.get(f"/services/{salon['cut']['id']}", headers=h).json()["is_active"] is False
    assert client.get("/public/lotus-salon/services").json() == []
