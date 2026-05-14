from pydantic import BaseModel, field_validator
from typing import Optional, List
from uuid import UUID
from datetime import date, time, datetime


class AttendanceCreate(BaseModel):
    employee_id: UUID
    date: date
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    status: str = "present"
    notes: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        valid = ("present", "absent", "late", "half_day")
        if v not in valid:
            raise ValueError(f"Status must be one of: {', '.join(valid)}")
        return v


class AttendanceUpdate(BaseModel):
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class AttendanceCheckIn(BaseModel):
    notes: Optional[str] = None


class AttendanceCheckOut(BaseModel):
    notes: Optional[str] = None


class AttendanceResponse(BaseModel):
    id: UUID
    employee_id: UUID
    date: date
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    status: str
    notes: Optional[str] = None
    created_at: datetime

    # Joined fields
    employee_name: Optional[str] = None
    employee_code: Optional[str] = None
    department_name: Optional[str] = None

    class Config:
        from_attributes = True


class AttendanceListResponse(BaseModel):
    records: List[AttendanceResponse]
    total: int
    page: int
    page_size: int


class AttendanceSummary(BaseModel):
    total_days: int
    present_days: int
    absent_days: int
    late_days: int
    half_days: int
    attendance_percentage: float
