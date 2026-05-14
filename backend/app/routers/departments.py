from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.department import Department
from app.models.employee import Employee
from app.schemas.department import (
    DepartmentCreate, DepartmentUpdate, DepartmentResponse,
    DepartmentListResponse, DepartmentStats,
)
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/departments", tags=["Departments"])


def _department_to_response(dept: Department, db: Session) -> DepartmentResponse:
    """Convert Department model to response with computed fields."""
    employee_count = db.query(func.count(Employee.id)).filter(Employee.department_id == dept.id).scalar() or 0
    head_name = None
    if dept.head:
        head_name = dept.head.full_name

    return DepartmentResponse(
        id=dept.id,
        name=dept.name,
        description=dept.description,
        head_id=dept.head_id,
        head_name=head_name,
        employee_count=employee_count,
        created_at=dept.created_at,
        updated_at=dept.updated_at,
    )


@router.get("", response_model=DepartmentListResponse)
def get_departments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all departments."""
    departments = db.query(Department).options(joinedload(Department.head)).order_by(Department.name).all()
    dept_responses = [_department_to_response(d, db) for d in departments]
    return DepartmentListResponse(departments=dept_responses, total=len(dept_responses))


@router.get("/stats", response_model=list[DepartmentStats])
def get_department_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get statistics for all departments."""
    departments = db.query(Department).all()
    stats = []
    for dept in departments:
        employees = db.query(Employee).filter(Employee.department_id == dept.id).all()
        active_count = sum(1 for e in employees if e.status == "active")
        on_leave_count = sum(1 for e in employees if e.status == "on_leave")
        salaries = [float(e.salary) for e in employees if e.salary]
        avg_salary = sum(salaries) / len(salaries) if salaries else None

        stats.append(DepartmentStats(
            id=dept.id,
            name=dept.name,
            employee_count=len(employees),
            active_count=active_count,
            on_leave_count=on_leave_count,
            avg_salary=avg_salary,
        ))
    return stats


@router.get("/{department_id}", response_model=DepartmentResponse)
def get_department(
    department_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single department."""
    # Clean ID and handle flexible lookup
    department_id = department_id.strip("'\"")
    from uuid import UUID
    try:
        UUID(department_id)
        dept = db.query(Department).options(joinedload(Department.head)).filter(Department.id == department_id).first()
    except ValueError:
        # If not a UUID, try to find by name (optional but helpful)
        dept = db.query(Department).options(joinedload(Department.head)).filter(Department.name == department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    return _department_to_response(dept, db)


@router.post("", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    req: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Create a new department."""
    # Validate head_id if provided
    if req.head_id:
        head_user = db.query(User).filter(User.id == req.head_id).first()
        if not head_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Head user not found")

    dept = Department(name=req.name, description=req.description, head_id=req.head_id)
    db.add(dept)
    db.commit()
    db.refresh(dept)

    dept = db.query(Department).options(joinedload(Department.head)).filter(Department.id == dept.id).first()
    log_activity(db, current_user.id, f"Created department: {dept.name}", "department", dept.id)

    return _department_to_response(dept, db)


@router.put("/{department_id}", response_model=DepartmentResponse)
def update_department(
    department_id: str,
    req: DepartmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Update a department."""
    # Clean ID
    department_id = department_id.strip("'\"")
    from uuid import UUID
    try:
        UUID(department_id)
        dept = db.query(Department).filter(Department.id == department_id).first()
    except ValueError:
        dept = db.query(Department).filter(Department.name == department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    if req.name is not None:
        # Check uniqueness
        existing = db.query(Department).filter(Department.name == req.name, Department.id != dept.id).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department name already exists")
        dept.name = req.name
    if req.description is not None:
        dept.description = req.description
    if req.head_id is not None:
        head_user = db.query(User).filter(User.id == req.head_id).first()
        if not head_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Head user not found")
        dept.head_id = req.head_id

    db.commit()
    db.refresh(dept)

    dept = db.query(Department).options(joinedload(Department.head)).filter(Department.id == dept.id).first()
    log_activity(db, current_user.id, f"Updated department: {dept.name}", "department", dept.id)

    return _department_to_response(dept, db)


@router.delete("/{department_id}")
def delete_department(
    department_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Delete a department (admin only)."""
    # Clean ID
    department_id = department_id.strip("'\"")
    from uuid import UUID
    try:
        UUID(department_id)
        dept = db.query(Department).filter(Department.id == department_id).first()
    except ValueError:
        dept = db.query(Department).filter(Department.name == department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    # Check if department has employees
    emp_count = db.query(func.count(Employee.id)).filter(Employee.department_id == dept.id).scalar()
    if emp_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete department with {emp_count} employee(s). Reassign them first.",
        )

    log_activity(db, current_user.id, f"Deleted department: {dept.name}", "department", dept.id)
    db.delete(dept)
    db.commit()

    return {"message": "Department deleted successfully"}
