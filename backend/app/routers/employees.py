from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.employee import Employee
from app.models.department import Department
from app.schemas.employee import (
    EmployeeCreate, EmployeeUpdate, EmployeeResponse,
    EmployeeListResponse,
)
from app.services.activity_service import log_activity
from app.services.email_service import send_employee_update_email

router = APIRouter(prefix="/api/employees", tags=["Employees"])


def _employee_to_response(emp: Employee) -> EmployeeResponse:
    """Convert Employee model to response schema with joined user/department data."""
    return EmployeeResponse(
        id=emp.id,
        user_id=emp.user_id,
        department_id=emp.department_id,
        employee_id=emp.employee_id,
        position=emp.position,
        phone=emp.phone,
        join_date=emp.join_date,
        status=emp.status,
        salary=float(emp.salary) if emp.salary else None,
        address=emp.address,
        created_at=emp.created_at,
        updated_at=emp.updated_at,
        first_name=emp.user.first_name if emp.user else None,
        last_name=emp.user.last_name if emp.user else None,
        full_name=f"{emp.user.first_name} {emp.user.last_name}" if emp.user else None,
        email=emp.user.email if emp.user else None,
        department_name=emp.department.name if emp.department else None,
        avatar_url=emp.user.avatar_url if emp.user else None,
        role=emp.user.role if emp.user else None,
    )


@router.get("", response_model=EmployeeListResponse)
def get_employees(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    department_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get paginated list of employees with search and filters."""
    query = db.query(Employee).options(
        joinedload(Employee.user),
        joinedload(Employee.department),
    )

    # Search by name, email, or employee ID
    if search:
        search_term = f"%{search}%"
        query = query.join(User).filter(
            or_(
                User.first_name.ilike(search_term),
                User.last_name.ilike(search_term),
                User.email.ilike(search_term),
                Employee.employee_id.ilike(search_term),
                Employee.position.ilike(search_term),
            )
        )

    # Filter by status
    if status_filter:
        query = query.filter(Employee.status == status_filter)

    # Filter by department
    if department_id:
        query = query.filter(Employee.department_id == department_id)

    total = query.count()
    employees = query.order_by(Employee.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return EmployeeListResponse(
        employees=[_employee_to_response(e) for e in employees],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single employee by ID."""
    # Handle flexible ID (both UUID and EMP-XXXX identifier)
    from uuid import UUID
    try:
        UUID(employee_id)
        emp = db.query(Employee).options(
            joinedload(Employee.user),
            joinedload(Employee.department),
        ).filter(Employee.id == employee_id).first()
    except ValueError:
        emp = db.query(Employee).options(
            joinedload(Employee.user),
            joinedload(Employee.department),
        ).filter(Employee.employee_id == employee_id).first()

    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    return _employee_to_response(emp)


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    req: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Create a new employee profile."""
    # Check if user already has an employee profile
    existing = db.query(Employee).filter(Employee.user_id == req.user_id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This user already has an employee profile")

    # Fetch user to update role and get info
    user = db.query(User).filter(User.id == req.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Auto-generate employee_id if not provided
    employee_id = req.employee_id
    if not employee_id:
        import uuid as uuid_pkg
        employee_id = f"EMP-{uuid_pkg.uuid4().hex[:6].upper()}"
        # Ensure uniqueness
        while db.query(Employee).filter(Employee.employee_id == employee_id).first():
            employee_id = f"EMP-{uuid_pkg.uuid4().hex[:6].upper()}"

    # Validate department if provided
    if req.department_id:
        dept = db.query(Department).filter(Department.id == req.department_id).first()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    emp = Employee(
        user_id=req.user_id,
        department_id=req.department_id,
        employee_id=employee_id,
        position=req.position,
        phone=req.phone,
        join_date=req.join_date,
        status=req.status,
        salary=req.salary,
        address=req.address,
    )
    
    # Update user role if provided
    if req.role:
        user.role = req.role
        
    db.add(emp)
    db.commit()
    db.refresh(emp)

    # Reload with relationships
    emp = db.query(Employee).options(
        joinedload(Employee.user),
        joinedload(Employee.department),
    ).filter(Employee.id == emp.id).first()

    log_activity(db, current_user.id, f"Created employee profile for {user.full_name}", "employee", emp.id)

    return _employee_to_response(emp)


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: str,
    req: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Update an employee's details."""
    # Handle flexible ID
    from uuid import UUID
    try:
        UUID(employee_id)
        emp = db.query(Employee).options(
            joinedload(Employee.user),
            joinedload(Employee.department),
        ).filter(Employee.id == employee_id).first()
    except ValueError:
        emp = db.query(Employee).options(
            joinedload(Employee.user),
            joinedload(Employee.department),
        ).filter(Employee.employee_id == employee_id).first()

    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    update_details = []
    if req.department_id is not None:
        dept = db.query(Department).filter(Department.id == req.department_id).first()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
        emp.department_id = req.department_id
        update_details.append("Department changed")
    if req.position is not None:
        update_details.append(f"Position changed to {req.position}")
        emp.position = req.position
    if req.phone is not None:
        emp.phone = req.phone
        update_details.append("Phone updated")
    if req.status is not None:
        update_details.append(f"Status changed to {req.status}")
        emp.status = req.status
    if req.salary is not None:
        emp.salary = req.salary
        update_details.append("Salary updated")
    if req.address is not None:
        emp.address = req.address
        update_details.append("Address updated")
    if req.role is not None and emp.user:
        emp.user.role = req.role
        update_details.append(f"Access role changed to {req.role}")

    db.commit()
    db.refresh(emp)

    # Reload with relationships
    emp = db.query(Employee).options(
        joinedload(Employee.user),
        joinedload(Employee.department),
    ).filter(Employee.id == emp.id).first()

    log_activity(db, current_user.id, f"Updated employee {emp.employee_id}", "employee", emp.id)

    # Send email notification about updates
    if update_details and emp.user:
        try:
            send_employee_update_email(
                db, emp.user.email, emp.user.full_name,
                ". ".join(update_details), emp.user_id
            )
        except Exception:
            pass

    return _employee_to_response(emp)


@router.delete("/{employee_id}")
def delete_employee(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Delete an employee profile (admin only)."""
    # Handle flexible ID
    from uuid import UUID
    try:
        UUID(employee_id)
        emp = db.query(Employee).filter(Employee.id == employee_id).first()
    except ValueError:
        emp = db.query(Employee).filter(Employee.employee_id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    log_activity(db, current_user.id, f"Deleted employee {emp.employee_id}", "employee", emp.id)

    db.delete(emp)
    db.commit()

    return {"message": "Employee deleted successfully"}


@router.get("/by-user/{user_id}", response_model=EmployeeResponse)
def get_employee_by_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get employee profile by user ID."""
    # Handle flexible ID (both UUID and EMP-XXXX identifier)
    from uuid import UUID
    try:
        UUID(user_id)
        emp = db.query(Employee).options(
            joinedload(Employee.user),
            joinedload(Employee.department),
        ).filter(Employee.user_id == user_id).first()
    except ValueError:
        # Fallback to employee_id if it's not a valid UUID
        emp = db.query(Employee).options(
            joinedload(Employee.user),
            joinedload(Employee.department),
        ).filter(Employee.employee_id == user_id).first()

    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee profile not found")

    return _employee_to_response(emp)
