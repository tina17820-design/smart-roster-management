import datetime as dt
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Calendar = Literal["ALL_DAYS", "EXCEPT_HOLIDAYS", "EXCEPT_SUNDAYS_AND_HOLIDAYS"]
Shift = Literal["GENERAL", "MORNING", "EVENING"]
Status = Literal["WORK", "WEEKLY_OFF", "HOLIDAY", "LEAVE", "COMP_OFF", "UNAVAILABLE"]


class EmployeeIn(BaseModel):
    name: str = Field(min_length=1)
    email: str = Field(min_length=3)
    pod_id: int
    weekly_offs: int = Field(1, ge=1, le=3)
    preferred_off: int | None = Field(None, ge=0, le=6)
    capacity: float = Field(1.0, gt=0, le=1.5)
    active: bool = True


class PodIn(BaseModel):
    name: str = Field(min_length=1)
    lead_id: int | None = None


class BrandIn(BaseModel):
    name: str = Field(min_length=1)
    priority: int = Field(1, ge=1, le=3)


class ProcessIn(BaseModel):
    brand_id: int
    name: str = Field(min_length=1)
    effort: float = Field(0.3, gt=0, le=1)
    shift: Shift = "GENERAL"


class RuleIn(BaseModel):
    brand_id: int
    process_id: int | None = None
    weekday: int | None = Field(None, ge=0, le=6)
    calendar: Calendar = "ALL_DAYS"
    min_staff: int = Field(1, ge=0, le=20)


class AssignmentIn(BaseModel):
    employee_id: int
    process_id: int
    role: Literal["PRIMARY", "BACKUP"] = "PRIMARY"


class LeaveIn(BaseModel):
    employee_id: int
    start_date: dt.date
    end_date: dt.date
    kind: Literal["LEAVE", "COMP_OFF"] = "LEAVE"
    status: Literal["PENDING", "APPROVED", "REJECTED"] = "APPROVED"

    @model_validator(mode="after")
    def ordered(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date is before start_date")
        return self


class AvailabilityIn(BaseModel):
    employee_id: int
    date: dt.date
    reason: str = ""


class HolidayIn(BaseModel):
    date: dt.date
    name: str = Field(min_length=1)


class GenerateIn(BaseModel):
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    from_date: dt.date | None = None


class EntryEdit(BaseModel):
    employee_id: int
    date: dt.date
    status: Status
    process_ids: list[int] | None = None  # None = the employee's own open processes
    preview: bool = False
