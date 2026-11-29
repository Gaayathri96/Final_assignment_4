# 📅 SlotEase: appointment booking SaaS for clinics and salons

Small clinics, salons and physiotherapy centres still take bookings by phone and WhatsApp. That leads to two customers in the
same slot, bookings that never get written down, and no record of no-shows. **SlotEase** fixes this for **Rs 499/month**:

- **Customers** open the business's link (e.g. `/lotus-salon`) and book in about 30 seconds: they pick a service, a date and a free slot, then enter their name and phone. The page is built for mobile first.
- **Owners** get one dashboard with today's appointments, a weekly calendar, services, working hours, one-tap **Completed / No-show**, and monthly stats.
- **Double bookings can't happen.** Every booking runs in a DB transaction with a row lock, and a unique index on `(business_id, start_time)` makes PostgreSQL itself refuse a second booking.
- **Multi-tenant:** each business is a separate tenant, and every query is filtered by `business_id`.

| Customer booking (mobile) | Second phone, same slot → 409 | Owner dashboard |
|---|---|---|
| ![booking](docs/screenshots/booking-mobile-form.png) | ![409](docs/screenshots/booking-mobile-409.png) | ![dashboard](docs/screenshots/dashboard-upcoming-day.png) |

More screenshots are in [`docs/screenshots/`](docs/screenshots): [confirmation](docs/screenshots/booking-mobile-confirmed.png), [today](docs/screenshots/dashboard-today.png), [week](docs/screenshots/dashboard-week.png), [stats](docs/screenshots/dashboard-stats.png), [hours](docs/screenshots/dashboard-hours.png).

---

## How it works

```
01 Open link ─► 02 Load slots ─► 03 Calculate ─────────────► 04 Book ─► 05 Lock + save ───────────────► 06 Notify
customer opens   GET /public/    working hours − booked        POST       SELECT business FOR UPDATE      201 + reference,
/lotus-salon     {slug}/slots    times, in steps of 15 min     bookings   re-check slot, INSERT;          owner e-mail,
                                 where the service fits                   unique index → 409 SLOT_TAKEN   WhatsApp link,
                                                                                                          dashboard
```

**Why double booking is impossible (3 layers)** (`backend/app/services/booking.py`):
1. `SELECT ... FOR UPDATE` on the business row means bookings for one business are handled one at a time.
2. Inside that lock, the slot is checked again against working hours **and overlapping** bookings. This blocks a 45-minute booking at 12:00 from clashing with one at 12:30.
3. The partial unique index `uq_appointments_business_start ON appointments(business_id, start_time) WHERE status <> 'cancelled'` is the last line of defence. If two inserts race, PostgreSQL raises `IntegrityError` and the API returns **409 `SLOT_TAKEN`**. Cancelled bookings are excluded from the index, so a cancelled slot can be booked again.

---

## Folder structure

```
.
├── backend/                  FastAPI API
│   ├── app/
│   │   ├── main.py           app, CORS, error format {"error","message"}
│   │   ├── config.py         settings from .env
│   │   ├── models/           6 SQLAlchemy tables
│   │   ├── schemas/          Pydantic request/response models
│   │   ├── routers/          auth.py, public.py (booking page), owner.py (dashboard)
│   │   ├── services/         slots.py, booking.py, stats.py, notifications.py
│   │   ├── auth/             bcrypt + JWT, current-user dependency
│   │   └── seed.py           demo data (2 tenants, ~1,000 appointments)
│   ├── alembic/versions/     migration 0001 (tables + unique index)
│   ├── scripts/demo.py       prints Output A / B / C + tenant isolation check
│   ├── tests/                23 pytest tests
│   ├── requirements.txt  ·  Dockerfile  ·  .env.example
├── frontend/                 React + TypeScript + Vite + Tailwind
│   └── src/pages/            Landing, AuthPages, BookingPage, Dashboard (+ dashboard/ tabs)
├── docs/                     screenshots + demo-output.txt
├── docker-compose.yml        Postgres (+ API) for local dev
├── render.yaml               Render blueprint (API + Postgres)
├── .github/workflows/ci.yml  lint + tests on Postgres + frontend build
└── skills/ agents/ .claude/  copied from the MicroSaaS template (patterns used to build this)
```

---

## Run it locally

Prerequisites: Python 3.11+, Node 20+, and Docker (or any PostgreSQL 14+).

```bash
# 1. Database
docker compose up -d db

# 2. Backend  (http://localhost:8000, API docs at /docs)
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows   |   source .venv/bin/activate  on macOS/Linux
pip install -r requirements-dev.txt
cp .env.example .env              # then set SECRET_KEY (and DATABASE_URL if not using docker)
alembic upgrade head              # creates the 6 tables + unique index
python -m app.seed --reset        # optional demo data
uvicorn app.main:app --reload

# 3. Frontend  (http://localhost:5173)
cd ../frontend
cp .env.example .env              # VITE_API_URL=http://localhost:8000
npm install
npm run dev
```

Demo logins created by the seed (demo only):

| Business | Booking page | Owner login |
|---|---|---|
| Lotus Unisex Salon (Tue–Sun 09:30–20:30, closed Mon) | `/lotus-salon` | `hello@lotussalon.in` / `Lotus@123` |
| Sunrise Physio Care (Mon–Sat, split shift 9–1 & 4–8) | `/sunrise-physio` | `owner@sunrisephysio.in` / `Physio@123` |

### Tests

```bash
cd backend
pytest -q                                                  # SQLite: 22 tests (concurrency test skipped)
docker exec final_assignment_4-db-1 createdb -U slotease slotease_test
TEST_DATABASE_URL=postgresql://slotease:slotease@localhost:5432/slotease_test pytest -q   # all 23, incl. 10 parallel bookings
python scripts/demo.py                                      # live demo against the running API
```

| Checklist item | Proven by |
|---|---|
| Two browsers book the same slot at once: one 201, one 409 | `test_concurrent_bookings_only_one_wins` (10 threads), `scripts/demo.py` Output B, screenshot `booking-mobile-409.png` |
| Business A cannot read or change Business B | `test_business_a_cannot_read_or_change_business_b`, demo "Tenant isolation" section |
| Slots respect hours, duration and existing bookings | `tests/test_slots.py` (split shifts, closing time, overlaps, closed days) |
| Mobile booking page | screenshots at 390 px width |
| Hashed passwords, secrets in `.env` | `test_register_login_me_and_password_is_hashed` (bcrypt `$2b$`); `.env` is in `.gitignore` |

---

## Sample input → output (our own data, not the brief's sample)

**Input:** a customer books *Haircut + Beard* at Lotus Unisex Salon for Tue 1 Dec, 5:00 PM.

```http
POST /public/lotus-salon/bookings
{ "service_id": 6, "start_time": "2026-12-01T17:00:00+05:30", "name": "Nandhini G", "phone": "98844 12345" }
```

**Output A: success**
```json
HTTP 201 Created
{
  "booking_id": "APT-20261201-2048",
  "service": "Haircut + Beard",
  "start_time": "2026-12-01T17:00:00+05:30",
  "end_time": "2026-12-01T17:45:00+05:30",
  "status": "booked",
  "message": "Booking confirmed at Lotus Unisex Salon, Tue 1 Dec, 5:00 PM",
  "whatsapp_link": "https://wa.me/919790098765?text=Hi%20Lotus%20Unisex%20Salon%2C%20I%20booked..."
}
```

**Output B: two phones press Confirm on 5:45 PM at the same moment**
```
Phone 1: HTTP 409 Conflict {"error": "SLOT_TAKEN", "message": "This slot was just booked. Please pick another time."}
Phone 2: HTTP 201 Created  {"booking_id": "APT-20261201-2049", ... "message": "Booking confirmed at Lotus Unisex Salon, Tue 1 Dec, 5:45 PM"}
```

**Output C: owner dashboard** (`GET /appointments?date=` + `GET /stats?month=`, also shown in the UI screenshot above)
```
LOTUS UNISEX SALON  |  Sun 29 Nov
17 bookings   0 no-shows   Est. Rs 8,100
TIME     CUSTOMER         SERVICE                STATUS
09:30    Swathi N         Haircut + Beard        Completed
10:15    Janani M         Haircut + Beard        Completed
...
18:45    Hari K           Bridal Makeup Trial    Completed
This month: 283 bookings | No-show rate 9% | Busiest day: Sunday | Revenue est. Rs 173,250
```

**Tenant isolation:** logged in as Sunrise Physio and trying Lotus Salon's data:
```
PATCH /appointments/986 (Lotus's) -> HTTP 404 {'error': 'NOT_FOUND', 'message': 'Appointment not found'}
GET /services/6 (Lotus's)         -> HTTP 404 {'error': 'NOT_FOUND', 'message': 'Service not found'}
```
The full run is in [`docs/demo-output.txt`](docs/demo-output.txt).

---

## Database (PostgreSQL, 6 tables)

| Table | Key columns | Purpose |
|---|---|---|
| `businesses` | id, name, **slug** (unique), phone, plan, timezone, created_at | One row per paying customer (tenant) |
| `users` | id, business_id → businesses, **email** (unique), password_hash (bcrypt), role | Owners and staff who log in |
| `services` | id, business_id, name, duration_min, price, is_active | e.g. Haircut, 30 min, Rs 250 |
| `working_hours` | id, business_id, weekday (0=Mon), open_time, close_time | When slots can be offered (several rows per day = split shift) |
| `customers` | id, business_id, name, phone · unique (business_id, phone) | History and repeat visits |
| `appointments` | id, business_id, service_id, customer_id, start_time, end_time, status | `booked / completed / cancelled / no_show` · **unique (business_id, start_time) where status ≠ cancelled** |

Check constraints: `end_time > start_time`, valid status, `open_time < close_time`, `0 ≤ weekday ≤ 6`, positive duration, price ≥ 0.
All timestamps are `timestamptz`, stored in UTC and returned in the business timezone (`+05:30`).

## API endpoints

Interactive docs: `http://localhost:8000/docs`. Errors always look like `{"error": "CODE", "message": "..."}`.

| Method + path | Who | What it does |
|---|---|---|
| `POST /auth/register` | Owner | Create the business + owner account (default hours Mon–Sat 10–19) → JWT |
| `POST /auth/login` | Owner | Email + password → JWT |
| `GET /auth/me` · `PATCH /business` | Owner | Current user/business · rename / change phone |
| `GET /public/{slug}` | Customer | Business name, phone, open weekdays |
| `GET /public/{slug}/services` | Customer | Active services of that business |
| `GET /public/{slug}/slots?service_id=&date=` | Customer | Free start times for that day |
| `POST /public/{slug}/bookings` | Customer | Create booking → **201**, or **409 SLOT_TAKEN**, or 422 INVALID_SLOT |
| `GET /appointments?date=` or `?start=&end=` | Owner | Day list (or week range) + summary (bookings, no-shows, est. revenue) |
| `PATCH /appointments/{id}` | Owner | `{"status": "completed" \| "no_show" \| "cancelled" \| "booked"}` |
| `GET/POST /services`, `GET/PUT/DELETE /services/{id}` | Owner | Manage services (delete hides a service that has bookings) |
| `GET /working-hours`, `PUT /working-hours` | Owner | Read / replace the weekly schedule |
| `GET /stats?month=YYYY-MM` | Owner | Bookings, no-show rate, revenue estimate, busiest day, top services |
| `GET /customers` | Owner | Customer history with no-show counts |

The no-show rate is `no_shows / (completed + no_shows)`. The revenue estimate is the sum of service prices for booked + completed appointments.

## Notifications
- **WhatsApp click-to-chat:** the booking response includes a `wa.me` link, so the customer can send the confirmation to the business in one tap. The dashboard has a WhatsApp reminder button for each appointment.
- **Email:** the owner gets a "New booking" email through **Resend** (`RESEND_API_KEY`) or **SMTP** (`SMTP_HOST` ...). It runs in a background task. When neither is configured, the email is only logged.

## Security
- Passwords are hashed with bcrypt. Login uses JWTs signed with HS256 (`SECRET_KEY` from `.env`, and the API refuses to start in production with the default key).
- `.env` files are git-ignored, and only `.env.example` files with placeholders are committed.
- Tenant isolation: owner endpoints take `business_id` from the token, never from the request. Another tenant's IDs return 404.
- Input validation uses Pydantic: phone numbers are normalised to `91XXXXXXXXXX`, slugs are restricted, and bookings are only allowed within the next 30 days.

## Deploy
1. **Database + API on Render:** New → Blueprint → choose this repo (`render.yaml`). Set `ALLOWED_ORIGINS` and `FRONTEND_URL` to your Vercel URL. The Docker image runs `alembic upgrade head` on start. To use Supabase or Neon instead, set `DATABASE_URL` to their connection string.
2. **Frontend on Vercel:** import the repo, set the root directory to `frontend` and the env var `VITE_API_URL=https://<your-render-api>.onrender.com`. `vercel.json` rewrites all routes to the SPA so `/lotus-salon` works.
3. Optional: run `python -m app.seed` once from the Render shell to load demo data.

Live URL: *add it here after deploying*.

## Stretch goals (not built yet)
Razorpay advance payment · automatic WhatsApp reminder 2 h before (Twilio) · multiple staff members with their own calendars (`users.role = staff` already exists).

Built with the [MicroSaaS template](skills/) patterns: FastAPI + React + PostgreSQL.
