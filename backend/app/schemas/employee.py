from pydantic import BaseModel, field_validator
from typing import Optional, List
from uuid import UUID
from datetime import date, datetime
from decimal import Decimal


class EmployeeCreate(BaseModel):
    user_id: UUID
    department_id: Optional[UUID] = None
    employee_id: Optional[str] = None
    position: str
    phone: Optional[str] = None
    join_date: Optional[date] = None
    status: str = "active"
    salary: Optional[Decimal] = None
    address: Optional[str] = None
    role: Optional[str] = "employee"

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        valid = ("active", "inactive", "on_leave", "terminated")
        if v not in valid:
            raise ValueError(f"Status must be one of: {', '.join(valid)}")
        return v




class EmployeeUpdate(BaseModel):
    department_id: Optional[UUID] = None
    position: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None
    salary: Optional[Decimal] = None
    address: Optional[str] = None
    role: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        if v is not None:
            valid = ("active", "inactive", "on_leave", "terminated")
            if v not in valid:
                raise ValueError(f"Status must be one of: {', '.join(valid)}")
        return v


class EmployeeResponse(BaseModel):
    id: UUID
    user_id: UUID
    department_id: Optional[UUID] = None
    employee_id: str
    position: str
    phone: Optional[str] = None
    join_date: date
    status: str
    salary: Optional[float] = None
    address: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    # Joined fields
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    department_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: Optional[str] = None

    class Config:
        from_attributes = True


class EmployeeListResponse(BaseModel):
    employees: List[EmployeeResponse]
    total: int
    page: int
    page_size: int
