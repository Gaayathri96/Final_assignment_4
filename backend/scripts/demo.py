"""End-to-end demo against a running API (default http://localhost:8000; override with API_URL).

Shows the three outputs from the brief using our own seeded data:
  A) a successful booking (201)            B) two phones booking the same slot at once (201 + 409)
  C) the owner's dashboard for a day       +  tenant isolation check (Business A vs Business B)

    python -m app.seed --reset && python scripts/demo.py
"""
import json
import os
import sys
import threading
from datetime import date, datetime, timedelta

import httpx

API = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
SLUG = "lotus-salon"
OWNER = {"email": "hello@lotussalon.in", "password": "Lotus@123"}
OTHER = {"email": "owner@sunrisephysio.in", "password": "Physio@123"}


def out(text: str = "") -> None:
    sys.stdout.write(text + "\n")


def show(title: str, r: httpx.Response) -> None:
    out(f"\n=== {title} ===")
    out(f"{r.request.method} {r.request.url.path}")
    out(f"HTTP {r.status_code} {r.reason_phrase}")
    out(json.dumps(r.json(), indent=2, ensure_ascii=False))


def login(c: httpx.Client, creds: dict) -> dict:
    r = c.post("/auth/login", json=creds)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def first_free_slot(c: httpx.Client, service_id: int) -> tuple[date, str]:
    d = date.today() + timedelta(days=1)
    for _ in range(14):
        slots = c.get(f"/public/{SLUG}/slots", params={"service_id": service_id, "date": str(d)}).json()["slots"]
        evening = [s for s in slots if "T17:" in s or "T18:" in s]
        if evening or slots:
            return d, (evening or slots)[0]
        d += timedelta(days=1)
    raise SystemExit("no free slot found in the next 2 weeks")


def main() -> None:
    with httpx.Client(base_url=API, timeout=15) as c:
        services = {s["name"]: s for s in c.get(f"/public/{SLUG}/services").json()}
        svc = services["Haircut + Beard"]
        day, start = first_free_slot(c, svc["id"])
        out(f"Free slots for '{svc['name']}' on {day}: first evening slot {start}")

        # ---- Output A: success ----
        r = c.post(f"/public/{SLUG}/bookings",
                   json={"service_id": svc["id"], "start_time": start, "name": "Nandhini G", "phone": "9884412345"})
        show("Output A: booking success", r)

        # ---- Output B: two phones, same slot, same moment ----
        _, race_slot = first_free_slot(c, svc["id"])
        barrier = threading.Barrier(2)
        results: dict[str, httpx.Response] = {}

        def phone(label: str, name: str, number: str) -> None:
            with httpx.Client(base_url=API, timeout=15) as pc:
                barrier.wait()
                results[label] = pc.post(f"/public/{SLUG}/bookings", json={
                    "service_id": svc["id"], "start_time": race_slot, "name": name, "phone": number})

        threads = [threading.Thread(target=phone, args=("Phone 1", "Saravanan M", "9940011223")),
                   threading.Thread(target=phone, args=("Phone 2", "Yamini K", "9940044556"))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        out(f"\n=== Output B: two phones book {race_slot} at the same moment ===")
        for label, resp in sorted(results.items()):
            body = resp.json()
            body.pop("whatsapp_link", None)
            out(f"{label}: HTTP {resp.status_code} {resp.reason_phrase} {json.dumps(body, ensure_ascii=False)}")

        # ---- Output C: owner dashboard ----
        h = login(c, OWNER)
        today = date.today()
        dash = c.get("/appointments", params={"date": str(today)}, headers=h).json()
        if not dash["appointments"]:
            today = day
            dash = c.get("/appointments", params={"date": str(today)}, headers=h).json()
        s = dash["summary"]
        stats = c.get("/stats", params={"month": f"{today:%Y-%m}"}, headers=h).json()
        out("\n=== Output C: owner dashboard ===")
        out(f"LOTUS UNISEX SALON  |  {datetime.combine(today, datetime.min.time()):%a %d %b}")
        out(f"{s['total']} bookings   {s['no_shows']} no-shows   Est. Rs {s['estimated_revenue']:,.0f}")
        out(f"{'TIME':<8} {'CUSTOMER':<16} {'SERVICE':<22} STATUS")
        for a in dash["appointments"]:
            label = {"booked": "Booked     [Complete] [No-show]", "completed": "Completed",
                     "no_show": "No-show", "cancelled": "Cancelled"}[a["status"]]
            out(f"{a['start_time'][11:16]:<8} {a['customer_name']:<16} {a['service']:<22} {label}")
        out(f"This month: {stats['total_bookings']} bookings | No-show rate {stats['no_show_rate']:.0f}% | "
            f"Busiest day: {stats['busiest_day']} | Revenue est. Rs {stats['revenue_estimate']:,.0f}")

        # ---- Tenant isolation ----
        out("\n=== Tenant isolation: logged in as Sunrise Physio, touching Lotus Salon data ===")
        other = login(c, OTHER)
        lotus_appt = dash["appointments"][0]["id"]
        r1 = c.patch(f"/appointments/{lotus_appt}", json={"status": "no_show"}, headers=other)
        r2 = c.get(f"/services/{svc['id']}", headers=other)
        seen = {a["id"] for a in
                c.get("/appointments", params={"date": str(today)}, headers=other).json()["appointments"]}
        out(f"PATCH /appointments/{lotus_appt} (Lotus's) -> HTTP {r1.status_code} {r1.json()}")
        out(f"GET /services/{svc['id']} (Lotus's)       -> HTTP {r2.status_code} {r2.json()}")
        lotus_ids = {a["id"] for a in dash["appointments"]}
        out(f"Sunrise's own list for {today}: {len(seen)} appointments, "
            f"Lotus appointment ids visible to Sunrise: {sorted(seen & lotus_ids) or 'none'}")


if __name__ == "__main__":
    main()
