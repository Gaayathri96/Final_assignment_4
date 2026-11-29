import enum
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.customer import Customer
from app.models.service import Service


class AppointmentStatus(str, enum.Enum):
    booked = "booked"
    completed = "completed"
    cancelled = "cancelled"
    no_show = "no_show"


ACTIVE_FILTER = "status <> 'cancelled'"


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        # The database itself refuses a second booking for the same slot of the same business.
        # Cancelled rows are excluded so a cancelled slot can be booked again.
        Index(
            "uq_appointments_business_start",
            "business_id",
            "start_time",
            unique=True,
            postgresql_where=text(ACTIVE_FILTER),
            sqlite_where=text(ACTIVE_FILTER),
        ),
        CheckConstraint("end_time > start_time", name="ck_appointments_time_order"),
        CheckConstraint(
            "status IN ('booked', 'completed', 'cancelled', 'no_show')", name="ck_appointments_status"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="RESTRICT"))
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="RESTRICT"))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default=AppointmentStatus.booked.value)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    service: Mapped[Service] = relationship()
    customer: Mapped[Customer] = relationship()
