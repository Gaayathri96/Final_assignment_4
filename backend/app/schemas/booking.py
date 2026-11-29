from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import Phone


class SlotsResponse(BaseModel):
    business: str
    service_id: int
    date: date
    timezone: str
    slots: list[str]  # ISO datetimes with offset, e.g. 2026-10-10T17:30:00+05:30


class BookingRequest(BaseModel):
    service_id: int
    start_time: datetime = Field(description="ISO datetime. Without an offset it is read in the business timezone.")
    name: str = Field(min_length=2, max_length=120)
    phone: Phone


class BookingResponse(BaseModel):
    booking_id: str
    service: str
    start_time: str
    end_time: str
    status: str
    message: str
    whatsapp_link: str


class AppointmentOut(BaseModel):
    id: int
    booking_id: str
    start_time: str
    end_time: str
    status: str
    service_id: int
    service: str
    price: float
    customer_name: str
    customer_phone: str
    whatsapp_link: str


class DaySummary(BaseModel):
    total: int
    booked: int
    completed: int
    no_shows: int
    cancelled: int
    estimated_revenue: float


class AppointmentList(BaseModel):
    start: date
    end: date
    timezone: str
    summary: DaySummary
    appointments: list[AppointmentOut]


class AppointmentUpdate(BaseModel):
    status: Literal["booked", "completed", "cancelled", "no_show"]


class StatsResponse(BaseModel):
    month: str
    total_bookings: int
    completed: int
    no_shows: int
    cancelled: int
    upcoming: int
    no_show_rate: float
    revenue_estimate: float
    busiest_day: str | None
    bookings_by_weekday: dict[str, int]
    top_services: list[dict]
