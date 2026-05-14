from pydantic import BaseModel, field_validator
from typing import Optional, List
from uuid import UUID
from datetime import date, datetime


class LeaveRequestCreate(BaseModel):
    leave_type: str
    start_date: date
    end_date: date
    reason: str

    @field_validator("leave_type")
    @classmethod
    def validate_leave_type(cls, v):
        valid = ("sick", "casual", "annual", "maternity", "other")
        if v not in valid:
            raise ValueError(f"Leave type must be one of: {', '.join(valid)}")
        return v

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v):
        if not v or len(v.strip()) < 5:
            raise ValueError("Reason must be at least 5 characters long")
        return v.strip()

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v, info):
        start = info.data.get("start_date")
        if start and v < start:
            raise ValueError("End date must be on or after start date")
        return v


class LeaveApprovalRequest(BaseModel):
    status: str
    admin_remarks: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        if v not in ("approved", "rejected"):
            raise ValueError("Status must be 'approved' or 'rejected'")
        return v


class LeaveRequestResponse(BaseModel):
    id: UUID
    employee_id: UUID
    approved_by: Optional[UUID] = None
    leave_type: str
    start_date: date
    end_date: date
    reason: str
    status: str
    admin_remarks: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    # Joined fields
    employee_name: Optional[str] = None
    employee_code: Optional[str] = None
    department_name: Optional[str] = None
    approver_name: Optional[str] = None
    total_days: Optional[int] = None

    class Config:
        from_attributes = True


class LeaveListResponse(BaseModel):
    requests: List[LeaveRequestResponse]
    total: int
    page: int
    page_size: int


class LeaveSummary(BaseModel):
    total_requests: int
    pending: int
    approved: int
    rejected: int
    sick_leaves: int
    casual_leaves: int
    annual_leaves: int
