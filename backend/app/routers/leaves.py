from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.employee import Employee
from app.models.leave_request import LeaveRequest
from app.models.notification import Notification
from app.schemas.leave import (
    LeaveRequestCreate, LeaveApprovalRequest, LeaveRequestResponse,
    LeaveListResponse, LeaveSummary,
)
from app.services.activity_service import log_activity
from app.services.email_service import send_leave_status_email

router = APIRouter(prefix="/api/leaves", tags=["Leave Management"])


def _leave_to_response(lr: LeaveRequest) -> LeaveRequestResponse:
    """Convert LeaveRequest model to response with joined fields."""
    emp_name = None
    emp_code = None
    dept_name = None
    approver_name = None
    total_days = None

    if lr.employee:
        emp_code = lr.employee.employee_id
        if lr.employee.user:
            emp_name = lr.employee.user.full_name
        if lr.employee.department:
            dept_name = lr.employee.department.name

    if lr.approver:
        approver_name = lr.approver.full_name

    if lr.start_date and lr.end_date:
        total_days = (lr.end_date - lr.start_date).days + 1

    return LeaveRequestResponse(
        id=lr.id,
        employee_id=lr.employee_id,
        approved_by=lr.approved_by,
        leave_type=lr.leave_type,
        start_date=lr.start_date,
        end_date=lr.end_date,
        reason=lr.reason,
        status=lr.status,
        admin_remarks=lr.admin_remarks,
        created_at=lr.created_at,
        updated_at=lr.updated_at,
        employee_name=emp_name,
        employee_code=emp_code,
        department_name=dept_name,
        approver_name=approver_name,
        total_days=total_days,
    )


@router.get("", response_model=LeaveListResponse)
def get_leaves(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    leave_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get leave requests with filters."""
    query = db.query(LeaveRequest).options(
        joinedload(LeaveRequest.employee).joinedload(Employee.user),
        joinedload(LeaveRequest.employee).joinedload(Employee.department),
        joinedload(LeaveRequest.approver),
    )

    # Employees can only see their own leave requests
    if current_user.role == "employee":
        emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
        if emp:
            query = query.filter(LeaveRequest.employee_id == emp.id)
        else:
            return LeaveListResponse(requests=[], total=0, page=page, page_size=page_size)

    if status_filter:
        query = query.filter(LeaveRequest.status == status_filter)
    if leave_type:
        query = query.filter(LeaveRequest.leave_type == leave_type)

    total = query.count()
    requests = query.order_by(LeaveRequest.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return LeaveListResponse(
        requests=[_leave_to_response(lr) for lr in requests],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=LeaveRequestResponse, status_code=status.HTTP_201_CREATED)
def create_leave_request(
    req: LeaveRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit a new leave request."""
    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee profile not found")

    lr = LeaveRequest(
        employee_id=emp.id,
        leave_type=req.leave_type,
        start_date=req.start_date,
        end_date=req.end_date,
        reason=req.reason,
    )
    db.add(lr)
    db.commit()
    db.refresh(lr)

    # Notify admins and HR
    admin_hr_users = db.query(User).filter(User.role.in_(["admin", "hr"]), User.is_active == True).all()
    for user in admin_hr_users:
        notif = Notification(
            user_id=user.id,
            title="New Leave Request",
            message=f"{current_user.full_name} has submitted a {req.leave_type} leave request.",
            type="info",
            link=f"/leaves",
        )
        db.add(notif)
    db.commit()

    lr = db.query(LeaveRequest).options(
        joinedload(LeaveRequest.employee).joinedload(Employee.user),
        joinedload(LeaveRequest.employee).joinedload(Employee.department),
        joinedload(LeaveRequest.approver),
    ).filter(LeaveRequest.id == lr.id).first()

    log_activity(db, current_user.id, f"Submitted {req.leave_type} leave request", "leave", lr.id)

    return _leave_to_response(lr)


@router.put("/{leave_id}/approve", response_model=LeaveRequestResponse)
def approve_reject_leave(
    leave_id: str,
    req: LeaveApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Approve or reject a leave request."""
    lr = db.query(LeaveRequest).options(
        joinedload(LeaveRequest.employee).joinedload(Employee.user),
        joinedload(LeaveRequest.employee).joinedload(Employee.department),
    ).filter(LeaveRequest.id == leave_id).first()

    if not lr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")

    if lr.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This leave request has already been processed")

    lr.status = req.status
    lr.approved_by = current_user.id
    lr.admin_remarks = req.admin_remarks

    # Update employee status if approved
    if req.status == "approved" and lr.employee:
        lr.employee.status = "on_leave"

    db.commit()
    db.refresh(lr)

    # Notify the employee
    if lr.employee and lr.employee.user:
        notif = Notification(
            user_id=lr.employee.user_id,
            title=f"Leave Request {req.status.capitalize()}",
            message=f"Your {lr.leave_type} leave request has been {req.status} by {current_user.full_name}.",
            type="success" if req.status == "approved" else "error",
            link=f"/leaves",
        )
        db.add(notif)
        db.commit()

        # Send email
        try:
            send_leave_status_email(
                db, lr.employee.user.email, lr.employee.user.full_name,
                lr.leave_type, req.status, req.admin_remarks, lr.employee.user_id
            )
        except Exception:
            pass

    lr = db.query(LeaveRequest).options(
        joinedload(LeaveRequest.employee).joinedload(Employee.user),
        joinedload(LeaveRequest.employee).joinedload(Employee.department),
        joinedload(LeaveRequest.approver),
    ).filter(LeaveRequest.id == lr.id).first()

    log_activity(db, current_user.id, f"{req.status.capitalize()} leave request", "leave", lr.id)

    return _leave_to_response(lr)


@router.get("/summary", response_model=LeaveSummary)
def get_leave_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get leave summary statistics."""
    query = db.query(LeaveRequest)

    if current_user.role == "employee":
        emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
        if emp:
            query = query.filter(LeaveRequest.employee_id == emp.id)
        else:
            return LeaveSummary(total_requests=0, pending=0, approved=0, rejected=0, sick_leaves=0, casual_leaves=0, annual_leaves=0)

    all_leaves = query.all()
    return LeaveSummary(
        total_requests=len(all_leaves),
        pending=sum(1 for l in all_leaves if l.status == "pending"),
        approved=sum(1 for l in all_leaves if l.status == "approved"),
        rejected=sum(1 for l in all_leaves if l.status == "rejected"),
        sick_leaves=sum(1 for l in all_leaves if l.leave_type == "sick"),
        casual_leaves=sum(1 for l in all_leaves if l.leave_type == "casual"),
        annual_leaves=sum(1 for l in all_leaves if l.leave_type == "annual"),
    )
