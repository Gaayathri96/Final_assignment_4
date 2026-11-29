"""Initial schema: 6 tables + unique (business_id, start_time) on appointments

Revision ID: 0001
Revises:
Create Date: 2026-11-29
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def _business_fk() -> sa.Column:
    return sa.Column(
        "business_id", sa.Integer, sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )


def upgrade() -> None:
    op.create_table(
        "businesses",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("slug", sa.String(60), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False),
        sa.Column("plan", sa.String(20), nullable=False, server_default="basic"),
        sa.Column("timezone", sa.String(50), nullable=False, server_default="Asia/Kolkata"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_businesses_slug", "businesses", ["slug"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        _business_fk(),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="owner"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_business_id", "users", ["business_id"])

    op.create_table(
        "services",
        sa.Column("id", sa.Integer, primary_key=True),
        _business_fk(),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("duration_min", sa.Integer, nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.CheckConstraint("duration_min > 0 AND duration_min <= 480", name="ck_services_duration"),
        sa.CheckConstraint("price >= 0", name="ck_services_price"),
    )
    op.create_index("ix_services_business_id", "services", ["business_id"])

    op.create_table(
        "working_hours",
        sa.Column("id", sa.Integer, primary_key=True),
        _business_fk(),
        sa.Column("weekday", sa.Integer, nullable=False),
        sa.Column("open_time", sa.Time, nullable=False),
        sa.Column("close_time", sa.Time, nullable=False),
        sa.CheckConstraint("weekday >= 0 AND weekday <= 6", name="ck_working_hours_weekday"),
        sa.CheckConstraint("open_time < close_time", name="ck_working_hours_order"),
    )
    op.create_index("ix_working_hours_business_id", "working_hours", ["business_id"])

    op.create_table(
        "customers",
        sa.Column("id", sa.Integer, primary_key=True),
        _business_fk(),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("business_id", "phone", name="uq_customers_business_phone"),
    )
    op.create_index("ix_customers_business_id", "customers", ["business_id"])

    op.create_table(
        "appointments",
        sa.Column("id", sa.Integer, primary_key=True),
        _business_fk(),
        sa.Column("service_id", sa.Integer, sa.ForeignKey("services.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("customer_id", sa.Integer, sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="booked"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("end_time > start_time", name="ck_appointments_time_order"),
        sa.CheckConstraint(
            "status IN ('booked', 'completed', 'cancelled', 'no_show')", name="ck_appointments_status"
        ),
    )
    op.create_index("ix_appointments_business_id", "appointments", ["business_id"])
    # THE rule that makes double booking impossible at the database level.
    # Cancelled rows are ignored so a cancelled slot can be booked again.
    op.create_index(
        "uq_appointments_business_start",
        "appointments",
        ["business_id", "start_time"],
        unique=True,
        postgresql_where=sa.text("status <> 'cancelled'"),
        sqlite_where=sa.text("status <> 'cancelled'"),
    )


def downgrade() -> None:
    for table in ("appointments", "customers", "working_hours", "services", "users", "businesses"):
        op.drop_table(table)
