from pydantic import BaseModel, field_validator
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class DepartmentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    head_id: Optional[UUID] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v or len(v.strip()) < 2:
            raise ValueError("Department name must be at least 2 characters")
        return v.strip()


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    head_id: Optional[UUID] = None


class DepartmentResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    head_id: Optional[UUID] = None
    head_name: Optional[str] = None
    employee_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DepartmentStats(BaseModel):
    id: UUID
    name: str
    employee_count: int
    active_count: int
    on_leave_count: int
    avg_salary: Optional[float] = None


class DepartmentListResponse(BaseModel):
    departments: List[DepartmentResponse]
    total: int
