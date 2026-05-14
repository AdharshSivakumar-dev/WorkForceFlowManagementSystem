from datetime import date, time, datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.employee import Employee
from app.models.attendance import Attendance
from app.schemas.attendance import (
    AttendanceCreate, AttendanceUpdate, AttendanceResponse,
    AttendanceListResponse, AttendanceSummary, AttendanceCheckIn, AttendanceCheckOut,
)
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/attendance", tags=["Attendance"])


def _attendance_to_response(att: Attendance) -> AttendanceResponse:
    """Convert Attendance model to response with joined fields."""
    emp_name = None
    emp_code = None
    dept_name = None
    if att.employee:
        emp_code = att.employee.employee_id
        if att.employee.user:
            emp_name = att.employee.user.full_name
        if att.employee.department:
            dept_name = att.employee.department.name

    return AttendanceResponse(
        id=att.id,
        employee_id=att.employee_id,
        date=att.date,
        check_in=att.check_in,
        check_out=att.check_out,
        status=att.status,
        notes=att.notes,
        created_at=att.created_at,
        employee_name=emp_name,
        employee_code=emp_code,
        department_name=dept_name,
    )


@router.get("", response_model=AttendanceListResponse)
def get_attendance(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    employee_id: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get attendance records with filters."""
    query = db.query(Attendance).options(
        joinedload(Attendance.employee).joinedload(Employee.user),
        joinedload(Attendance.employee).joinedload(Employee.department),
    )

    if employee_id:
        query = query.filter(Attendance.employee_id == employee_id)
    if start_date:
        query = query.filter(Attendance.date >= start_date)
    if end_date:
        query = query.filter(Attendance.date <= end_date)
    if status_filter:
        query = query.filter(Attendance.status == status_filter)

    # If employee role, only show their own attendance
    if current_user.role == "employee":
        emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
        if emp:
            query = query.filter(Attendance.employee_id == emp.id)
        else:
            return AttendanceListResponse(records=[], total=0, page=page, page_size=page_size)

    total = query.count()
    records = query.order_by(Attendance.date.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return AttendanceListResponse(
        records=[_attendance_to_response(a) for a in records],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/check-in", response_model=AttendanceResponse)
def check_in(
    req: AttendanceCheckIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Check in for today."""
    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee profile not found")

    today = date.today()
    existing = db.query(Attendance).filter(
        Attendance.employee_id == emp.id,
        Attendance.date == today,
    ).first()

    if existing and existing.check_in:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already checked in today")

    now = datetime.now().time()
    # Consider late if after 9:30 AM
    is_late = now > time(9, 30)

    if existing:
        existing.check_in = now
        existing.status = "late" if is_late else "present"
        if req.notes:
            existing.notes = req.notes
        db.commit()
        db.refresh(existing)
        att = existing
    else:
        att = Attendance(
            employee_id=emp.id,
            date=today,
            check_in=now,
            status="late" if is_late else "present",
            notes=req.notes,
        )
        db.add(att)
        db.commit()
        db.refresh(att)

    att = db.query(Attendance).options(
        joinedload(Attendance.employee).joinedload(Employee.user),
        joinedload(Attendance.employee).joinedload(Employee.department),
    ).filter(Attendance.id == att.id).first()

    log_activity(db, current_user.id, "Checked in", "attendance", att.id)

    return _attendance_to_response(att)


@router.post("/check-out", response_model=AttendanceResponse)
def check_out(
    req: AttendanceCheckOut,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Check out for today."""
    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee profile not found")

    today = date.today()
    att = db.query(Attendance).filter(
        Attendance.employee_id == emp.id,
        Attendance.date == today,
    ).first()

    if not att or not att.check_in:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You haven't checked in today")

    if att.check_out:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already checked out today")

    now = datetime.now().time()
    att.check_out = now

    # Check if half day (less than 4 hours)
    if att.check_in:
        check_in_minutes = att.check_in.hour * 60 + att.check_in.minute
        check_out_minutes = now.hour * 60 + now.minute
        hours_worked = (check_out_minutes - check_in_minutes) / 60
        if hours_worked < 4:
            att.status = "half_day"

    if req.notes:
        att.notes = (att.notes or "") + f" | Checkout: {req.notes}"

    db.commit()
    db.refresh(att)

    att = db.query(Attendance).options(
        joinedload(Attendance.employee).joinedload(Employee.user),
        joinedload(Attendance.employee).joinedload(Employee.department),
    ).filter(Attendance.id == att.id).first()

    log_activity(db, current_user.id, "Checked out", "attendance", att.id)

    return _attendance_to_response(att)


@router.post("", response_model=AttendanceResponse, status_code=status.HTTP_201_CREATED)
def create_attendance(
    req: AttendanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Manually create an attendance record (admin/HR only)."""
    # Check for duplicate
    existing = db.query(Attendance).filter(
        Attendance.employee_id == req.employee_id,
        Attendance.date == req.date,
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance record already exists for this date")

    att = Attendance(
        employee_id=req.employee_id,
        date=req.date,
        check_in=req.check_in,
        check_out=req.check_out,
        status=req.status,
        notes=req.notes,
    )
    db.add(att)
    db.commit()
    db.refresh(att)

    att = db.query(Attendance).options(
        joinedload(Attendance.employee).joinedload(Employee.user),
        joinedload(Attendance.employee).joinedload(Employee.department),
    ).filter(Attendance.id == att.id).first()

    log_activity(db, current_user.id, f"Created attendance record", "attendance", att.id)

    return _attendance_to_response(att)


@router.get("/summary/{employee_id}", response_model=AttendanceSummary)
def get_attendance_summary(
    employee_id: str,
    month: Optional[int] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get attendance summary for an employee."""
    today = date.today()
    target_month = month or today.month
    target_year = year or today.year

    records = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        func.extract("month", Attendance.date) == target_month,
        func.extract("year", Attendance.date) == target_year,
    ).all()

    total_days = len(records)
    present = sum(1 for r in records if r.status == "present")
    absent = sum(1 for r in records if r.status == "absent")
    late = sum(1 for r in records if r.status == "late")
    half = sum(1 for r in records if r.status == "half_day")
    pct = (present + late + half * 0.5) / total_days * 100 if total_days > 0 else 0

    return AttendanceSummary(
        total_days=total_days,
        present_days=present,
        absent_days=absent,
        late_days=late,
        half_days=half,
        attendance_percentage=round(pct, 1),
    )


@router.get("/today", response_model=Optional[AttendanceResponse])
def get_today_attendance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get current user's attendance for today."""
    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not emp:
        return None

    att = db.query(Attendance).options(
        joinedload(Attendance.employee).joinedload(Employee.user),
        joinedload(Attendance.employee).joinedload(Employee.department),
    ).filter(
        Attendance.employee_id == emp.id,
        Attendance.date == date.today(),
    ).first()

    if not att:
        return None

    return _attendance_to_response(att)
