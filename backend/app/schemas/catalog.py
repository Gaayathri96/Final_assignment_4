from datetime import time

from pydantic import BaseModel, Field, model_validator


class ServiceIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    duration_min: int = Field(gt=0, le=480)
    price: float = Field(ge=0)
    is_active: bool = True


class ServiceOut(BaseModel):
    id: int
    name: str
    duration_min: int
    price: float
    is_active: bool

    model_config = {"from_attributes": True}


class PublicServiceOut(BaseModel):
    id: int
    name: str
    duration_min: int
    price: float

    model_config = {"from_attributes": True}


class WorkingHoursIn(BaseModel):
    weekday: int = Field(ge=0, le=6, description="0 = Monday ... 6 = Sunday")
    open_time: time
    close_time: time

    @model_validator(mode="after")
    def check_order(self) -> "WorkingHoursIn":
        if self.open_time >= self.close_time:
            raise ValueError("open_time must be before close_time")
        return self


class WorkingHoursOut(WorkingHoursIn):
    id: int

    model_config = {"from_attributes": True}
