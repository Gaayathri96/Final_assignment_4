"""Demo data: two tenants with services, working hours and ~2 months of realistic appointments.

    python -m app.seed            # create (skips businesses that already exist)
    python -m app.seed --reset    # delete the demo tenants first, then create

Logins (demo only):
    owner@sunrisephysio.in / Physio@123   -> booking page /sunrise-physio
    hello@lotussalon.in    / Lotus@123    -> booking page /lotus-salon
"""
import logging
import random
import sys
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.auth.security import hash_password
from app.database import SessionLocal
from app.models import Appointment, Business, Customer, Service, User, WorkingHours
from app.services.slots import Interval, candidate_slots
from app.timeutil import as_utc, now_utc

logger = logging.getLogger("slotease.seed")

TENANTS = [
    {
        "name": "Sunrise Physio Care",
        "slug": "sunrise-physio",
        "phone": "919443012345",
        "email": "owner@sunrisephysio.in",
        "password": "Physio@123",
        # Mon-Sat split shift 09:00-13:00 and 16:00-20:00, Sunday closed
        "hours": [(d, time(9), time(13)) for d in range(6)] + [(d, time(16), time(20)) for d in range(6)],
        "services": [("Consultation", 30, 400), ("Back Pain Therapy", 45, 750),
                     ("Knee Rehab Session", 60, 900), ("Sports Injury Massage", 45, 800)],
        "per_day": (5, 9),
    },
    {
        "name": "Lotus Unisex Salon",
        "slug": "lotus-salon",
        "phone": "919790098765",
        "email": "hello@lotussalon.in",
        "password": "Lotus@123",
        # Tuesday-Sunday 09:30-20:30, Monday holiday (common for salons in Tamil Nadu)
        "hours": [(d, time(9, 30), time(20, 30)) for d in range(1, 7)],
        "services": [("Haircut", 30, 250), ("Haircut + Beard", 45, 400), ("Beard Trim", 15, 150),
                     ("Hair Spa", 60, 900), ("Facial", 45, 650), ("Bridal Makeup Trial", 90, 2500)],
        "per_day": (7, 14),
    },
]

FIRST = ["Priya", "Arun", "Karthik", "Divya", "Meena", "Suresh", "Lakshmi", "Vignesh", "Anitha", "Rahul",
         "Kavya", "Sanjay", "Deepa", "Hari", "Nithya", "Gokul", "Revathi", "Prakash", "Swathi", "Manoj",
         "Ramya", "Ashwin", "Janani", "Dinesh", "Keerthana", "Bala", "Sowmya", "Ajith", "Harini", "Vimal"]
INITIAL = "RKSPMVNTAG"


def _reset(db, slug: str) -> None:
    b = db.scalars(select(Business).where(Business.slug == slug)).first()
    if b is None:
        return
    for model in (Appointment, Customer, Service, WorkingHours, User):
        db.query(model).filter(model.business_id == b.id).delete()
    db.delete(b)
    db.commit()


def _seed_tenant(db, t: dict, rng: random.Random) -> None:
    if db.scalars(select(Business).where(Business.slug == t["slug"])).first():
        logger.info("%s exists, skipping (use --reset to recreate)", t["slug"])
        return
    b = Business(name=t["name"], slug=t["slug"], phone=t["phone"], plan="basic", timezone="Asia/Kolkata")
    db.add(b)
    db.flush()
    db.add(User(business_id=b.id, email=t["email"], password_hash=hash_password(t["password"]), role="owner"))
    for wd, o, c in t["hours"]:
        db.add(WorkingHours(business_id=b.id, weekday=wd, open_time=o, close_time=c))
    services = [Service(business_id=b.id, name=n, duration_min=d, price=p) for n, d, p in t["services"]]
    db.add_all(services)

    customers = []
    for i in range(45):
        name = f"{FIRST[i % len(FIRST)]} {INITIAL[(i * 7) % len(INITIAL)]}"
        customers.append(Customer(business_id=b.id, name=name, phone=f"9198{rng.randint(10000000, 99999999)}"))
    db.add_all(customers)
    db.flush()

    zone = ZoneInfo(b.timezone)
    now = now_utc()
    today = now.astimezone(zone).date()
    start_day = date(today.year, today.month, 1) - timedelta(days=31)  # last month + this month
    hours_by_day: dict[int, list[tuple[time, time]]] = {}
    for wd, o, c in t["hours"]:
        hours_by_day.setdefault(wd, []).append((o, c))

    d = start_day
    count = 0
    while d <= today + timedelta(days=6):
        windows = [Interval(datetime.combine(d, o, tzinfo=zone), datetime.combine(d, c, tzinfo=zone))
                   for o, c in hours_by_day.get(d.weekday(), [])]
        if windows:
            lo, hi = t["per_day"]
            weekend_boost = 4 if d.weekday() >= 5 else 0  # Saturdays/Sundays are busier
            wanted = rng.randint(lo, hi) + weekend_boost
            if d > today:
                wanted = max(1, wanted // 3)  # future days are only partly booked
            busy: list[Interval] = []
            for _ in range(wanted * 3):
                if len(busy) >= wanted:
                    break
                svc = rng.choice(services)
                options = [s for s in candidate_slots(windows, svc.duration_min, 15)
                           if not any(s.overlaps(x) for x in busy)]
                if not options:
                    continue
                slot = rng.choice(options)
                busy.append(slot)
                if slot.end <= now:
                    status = rng.choices(["completed", "no_show", "cancelled"], [90, 7, 3])[0]
                else:
                    status = rng.choices(["booked", "cancelled"], [95, 5])[0]
                db.add(Appointment(business_id=b.id, service_id=svc.id, customer_id=rng.choice(customers).id,
                                   start_time=as_utc(slot.start), end_time=as_utc(slot.end), status=status))
                count += 1
        d += timedelta(days=1)
    db.commit()
    logger.info("Seeded %s (/%s) with %d appointments", t["name"], t["slug"], count)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rng = random.Random(2026)
    with SessionLocal() as db:
        if "--reset" in sys.argv:
            for t in TENANTS:
                _reset(db, t["slug"])
        for t in TENANTS:
            _seed_tenant(db, t, rng)


if __name__ == "__main__":
    main()
