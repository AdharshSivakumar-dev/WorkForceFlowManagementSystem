from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import APIRouter, Depends, Query
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.employee import Employee
from app.models.department import Department
from app.models.attendance import Attendance
from app.models.leave_request import LeaveRequest
from app.models.activity import Activity
from app.models.notification import Notification

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get dashboard overview statistics."""
    total_employees = db.query(func.count(Employee.id)).scalar() or 0
    active_employees = db.query(func.count(Employee.id)).filter(Employee.status == "active").scalar() or 0
    total_departments = db.query(func.count(Department.id)).scalar() or 0
    pending_leaves = db.query(func.count(LeaveRequest.id)).filter(LeaveRequest.status == "pending").scalar() or 0

    # Today's attendance
    today = date.today()
    today_present = db.query(func.count(Attendance.id)).filter(
        Attendance.date == today,
        Attendance.status.in_(["present", "late"]),
    ).scalar() or 0

    today_absent = db.query(func.count(Attendance.id)).filter(
        Attendance.date == today,
        Attendance.status == "absent",
    ).scalar() or 0

    total_users = db.query(func.count(User.id)).scalar() or 0
    on_leave = db.query(func.count(Employee.id)).filter(Employee.status == "on_leave").scalar() or 0

    # Recent activities
    activities = db.query(Activity).order_by(Activity.created_at.desc()).limit(5).all()
    recent_activities = []
    for act in activities:
        user = db.query(User).filter(User.id == act.user_id).first()
        recent_activities.append({
            "id": str(act.id),
            "description": act.action,
            "action": act.action,
            "entity_type": act.entity_type,
            "user_name": user.full_name if user else "Unknown",
            "created_at": act.created_at.isoformat(),
        })

    return {
        "total_employees": total_employees,
        "active_employees": active_employees,
        "total_departments": total_departments,
        "pending_leaves": pending_leaves,
        "present_today": today_present,
        "today_absent": today_absent,
        "total_users": total_users,
        "employees_on_leave": on_leave,
        "recent_activities": recent_activities,
    }


@router.get("/department-summary")
def get_department_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get employee count per department for charts."""
    departments = db.query(Department).all()
    summary = []
    for dept in departments:
        count = db.query(func.count(Employee.id)).filter(Employee.department_id == dept.id).scalar() or 0
        summary.append({"name": dept.name, "employee_count": count})
    return summary


@router.get("/attendance-overview")
def get_attendance_overview(
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get attendance overview for the last N days."""
    from datetime import timedelta
    today = date.today()
    overview = []

    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        present = db.query(func.count(Attendance.id)).filter(
            Attendance.date == d,
            Attendance.status.in_(["present", "late"]),
        ).scalar() or 0
        absent = db.query(func.count(Attendance.id)).filter(
            Attendance.date == d,
            Attendance.status == "absent",
        ).scalar() or 0
        late = db.query(func.count(Attendance.id)).filter(
            Attendance.date == d,
            Attendance.status == "late",
        ).scalar() or 0

        overview.append({
            "date": d.isoformat(),
            "present": present,
            "absent": absent,
            "late": late,
        })

    return overview


@router.get("/recent-activities")
def get_recent_activities(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get recent system activities."""
    activities = db.query(Activity).order_by(Activity.created_at.desc()).limit(limit).all()
    result = []
    for act in activities:
        user = db.query(User).filter(User.id == act.user_id).first()
        result.append({
            "id": str(act.id),
            "action": act.action,
            "entity_type": act.entity_type,
            "user_name": user.full_name if user else "Unknown",
            "user_avatar": user.avatar_url if user else None,
            "created_at": act.created_at.isoformat(),
            "metadata": act.metadata_json,
        })
    return result


@router.get("/leave-overview")
def get_leave_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get leave statistics for charts."""
    leave_types = ["sick", "casual", "annual", "maternity", "other"]
    overview = []
    for lt in leave_types:
        count = db.query(func.count(LeaveRequest.id)).filter(LeaveRequest.leave_type == lt).scalar() or 0
        approved = db.query(func.count(LeaveRequest.id)).filter(
            LeaveRequest.leave_type == lt,
            LeaveRequest.status == "approved",
        ).scalar() or 0
        overview.append({"type": lt, "total": count, "approved": approved})
    return overview
