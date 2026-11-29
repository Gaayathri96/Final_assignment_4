# CLAUDE.md - SlotEase project rules

Based on the MicroSaaS template rules. See `skills/` and `agents/` for the template's patterns.

## Stack
- Backend: FastAPI + SQLAlchemy 2 + Alembic (`backend/`)
- Frontend: React + TypeScript + Vite + Tailwind v4 (`frontend/`)
- DB: PostgreSQL. Times are stored in UTC and shown in the business timezone (`Asia/Kolkata`).

## Non-negotiable rules
- **Tenant isolation:** every owner query filters by `business_id` from the JWT user. Never trust an ID from the client
  without that filter. If a row belongs to another business, return 404, never 403, so its existence is not revealed.
- **No double booking:** bookings go through `app/services/booking.py::create_booking` (row lock + overlap check +
  unique index `uq_appointments_business_start`). Never insert appointments any other way in app code.
- Schema changes need an Alembic migration in `backend/alembic/versions/`.
- No `print()` (use `logging`), no plain passwords (bcrypt), no hardcoded secrets (use `.env`), no `any` in TypeScript.

## Validation
```bash
cd backend && ruff check . && pytest -q          # add TEST_DATABASE_URL=postgresql://... for the concurrency test
cd frontend && npm run build                     # type-check + build
```
