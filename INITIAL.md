# INITIAL.md - SlotEase

> Product definition, filled in from the MicroSaaS template's `INITIAL.md`.

## PRODUCT

**Name:** SlotEase

**Description:** Appointment booking SaaS for small clinics, salons and physiotherapy centres. Customers book online in
about 30 seconds from a public link (`/glow-salon`). Owners run the day from one dashboard, and the database makes
double bookings impossible.

**Type:** Multi-tenant SaaS, Rs 499 / month per business

## TECH STACK

| Layer | Choice |
|-------|--------|
| Backend | FastAPI + SQLAlchemy 2 + Alembic |
| Frontend | React + TypeScript + Vite + Tailwind CSS |
| Database | PostgreSQL (Docker locally, Supabase/Neon/Render in production) |
| Auth | JWT, bcrypt password hashes |
| Notifications | Email (Resend or SMTP) + WhatsApp click-to-chat links |
| Payments | None (stretch: Razorpay advance) |

## MODULES

### Module 1: Auth + tenants
**Models:** Business, User. **Endpoints:** `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `PATCH /business`.
**Pages:** `/register`, `/login`.

### Module 2: Catalog
**Models:** Service, WorkingHours. **Endpoints:** CRUD `/services`, `GET/PUT /working-hours`.
**Pages:** Dashboard → Services, Hours.

### Module 3: Booking (public)
**Models:** Customer, Appointment (unique `business_id, start_time`).
**Endpoints:** `GET /public/{slug}`, `/public/{slug}/services`, `/public/{slug}/slots`, `POST /public/{slug}/bookings`.
**Pages:** `/{slug}` (mobile-first).

### Module 4: Dashboard
**Endpoints:** `GET /appointments`, `PATCH /appointments/{id}`, `GET /stats`, `GET /customers`.
**Pages:** Dashboard → Today, Week, Stats, Customers.

## MVP SCOPE
- [x] Owner registration/login
- [x] Public booking page with free-slot calculation
- [x] Double-booking protection (row lock + overlap check + DB unique index)
- [x] Dashboard: today, week, status updates, services, hours, stats
- [x] Tenant isolation on every query

## ACCEPTANCE CRITERIA
- [x] Two simultaneous bookings for one slot: one 201, one 409 (`tests/test_booking.py`, `scripts/demo.py`)
- [x] Business A cannot read/change Business B (`tests/test_tenancy_and_dashboard.py`)
- [x] Slots respect hours, duration and existing bookings (`tests/test_slots.py`)
- [x] Mobile-friendly booking page
- [x] Hashed passwords, secrets only in `.env`
