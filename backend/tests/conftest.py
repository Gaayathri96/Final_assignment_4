"""Test fixtures.

By default tests run on a throw-away SQLite file. Set TEST_DATABASE_URL to a Postgres database
(e.g. postgresql://slotease:slotease@localhost:5432/slotease_test) to also run the real
concurrent double-booking test, which needs row locks.
"""
import os
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db, make_engine
from app.main import app

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test_slotease.db")
IS_POSTGRES = TEST_DB_URL.startswith("postgresql")

engine = make_engine(TEST_DB_URL)
TestSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def session_factory():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield TestSession
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(session_factory):
    def override():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def next_weekday(weekday: int) -> date:
    """The first given weekday (0=Mon) at least 2 days from today: always bookable, never 'past'."""
    d = date.today() + timedelta(days=2)
    while d.weekday() != weekday:
        d += timedelta(days=1)
    return d


def register(client: TestClient, name: str, email: str, slug: str, phone: str = "9876500000") -> dict:
    r = client.post(
        "/auth/register",
        json={"business_name": name, "slug": slug, "phone": phone, "email": email, "password": "secret123"},
    )
    assert r.status_code == 201, r.text
    data = r.json()
    return {"headers": {"Authorization": f"Bearer {data['access_token']}"}, "business": data["business"]}


@pytest.fixture
def physio(client):
    """Tenant A: a physiotherapy centre in Coimbatore with two services."""
    t = register(client, "Sunrise Physio Care", "owner@sunrisephysio.in", "sunrise-physio", "9443012345")
    h = t["headers"]
    t["consult"] = client.post("/services", headers=h, json={"name": "Consultation", "duration_min": 30, "price": 400}).json()
    t["therapy"] = client.post("/services", headers=h, json={"name": "Back Pain Therapy", "duration_min": 45, "price": 750}).json()
    return t


@pytest.fixture
def salon(client):
    """Tenant B: a salon in Madurai."""
    t = register(client, "Lotus Unisex Salon", "hello@lotussalon.in", "lotus-salon", "9790098765")
    t["cut"] = client.post(
        "/services", headers=t["headers"], json={"name": "Hair Spa", "duration_min": 60, "price": 900}
    ).json()
    return t
