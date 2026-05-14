import io
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.employee import Employee
from app.models.department import Department
from app.models.attendance import Attendance
from app.models.leave_request import LeaveRequest

router = APIRouter(prefix="/api/reports", tags=["Reports"])


def _get_employee_report_data(db: Session, department_id: Optional[str] = None):
    """Get employee data for reports."""
    query = db.query(Employee).options(
        joinedload(Employee.user),
        joinedload(Employee.department),
    )
    if department_id:
        query = query.filter(Employee.department_id == department_id)

    employees = query.all()
    data = []
    for emp in employees:
        data.append({
            "Employee ID": emp.employee_id,
            "Name": emp.user.full_name if emp.user else "",
            "Email": emp.user.email if emp.user else "",
            "Department": emp.department.name if emp.department else "Unassigned",
            "Position": emp.position,
            "Status": emp.status.capitalize(),
            "Join Date": emp.join_date.isoformat() if emp.join_date else "",
            "Phone": emp.phone or "",
        })
    return data


def _get_attendance_report_data(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None, department_id: Optional[str] = None):
    """Get attendance data for reports."""
    query = db.query(Attendance).options(
        joinedload(Attendance.employee).joinedload(Employee.user),
        joinedload(Attendance.employee).joinedload(Employee.department),
    )
    if start_date:
        query = query.filter(Attendance.date >= start_date)
    if end_date:
        query = query.filter(Attendance.date <= end_date)
    if department_id:
        query = query.join(Employee).filter(Employee.department_id == department_id)

    records = query.order_by(Attendance.date.desc()).all()
    data = []
    for att in records:
        data.append({
            "Date": att.date.isoformat(),
            "Employee ID": att.employee.employee_id if att.employee else "",
            "Employee Name": att.employee.user.full_name if att.employee and att.employee.user else "",
            "Department": att.employee.department.name if att.employee and att.employee.department else "",
            "Check In": str(att.check_in) if att.check_in else "",
            "Check Out": str(att.check_out) if att.check_out else "",
            "Status": att.status.capitalize(),
            "Notes": att.notes or "",
        })
    return data


def _get_leave_report_data(db: Session, status_filter: Optional[str] = None, department_id: Optional[str] = None):
    """Get leave data for reports."""
    query = db.query(LeaveRequest).options(
        joinedload(LeaveRequest.employee).joinedload(Employee.user),
        joinedload(LeaveRequest.employee).joinedload(Employee.department),
        joinedload(LeaveRequest.approver),
    )
    if status_filter:
        query = query.filter(LeaveRequest.status == status_filter)
    if department_id:
        query = query.join(Employee).filter(Employee.department_id == department_id)

    records = query.order_by(LeaveRequest.created_at.desc()).all()
    data = []
    for lr in records:
        data.append({
            "Employee ID": lr.employee.employee_id if lr.employee else "",
            "Employee Name": lr.employee.user.full_name if lr.employee and lr.employee.user else "",
            "Department": lr.employee.department.name if lr.employee and lr.employee.department else "",
            "Leave Type": lr.leave_type.capitalize(),
            "Start Date": lr.start_date.isoformat(),
            "End Date": lr.end_date.isoformat(),
            "Days": (lr.end_date - lr.start_date).days + 1,
            "Status": lr.status.capitalize(),
            "Reason": lr.reason,
            "Approved By": lr.approver.full_name if lr.approver else "",
        })
    return data


def _generate_excel(data: list, sheet_name: str = "Report"):
    """Generate Excel file from data."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_name

    if not data:
        ws.append(["No data available"])
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    # Header style
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    # Write headers
    headers = list(data[0].keys())
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    # Write data
    for row_idx, row_data in enumerate(data, 2):
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=row_data[header])
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="left", vertical="center")

    # Auto-fit column width
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def _generate_pdf(data: list, title: str = "Report"):
    """Generate PDF file from data."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(A4), topMargin=30, bottomMargin=30)
    elements = []
    styles = getSampleStyleSheet()

    # Title
    title_style = styles["Title"]
    elements.append(Paragraph(title, title_style))
    elements.append(Spacer(1, 20))

    if not data:
        elements.append(Paragraph("No data available", styles["Normal"]))
        doc.build(elements)
        output.seek(0)
        return output

    # Table data
    headers = list(data[0].keys())
    table_data = [headers]
    for row in data:
        table_data.append([str(row.get(h, ""))[:50] for h in headers])

    # Create table
    t = Table(table_data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3B82F6")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
        ("TOPPADDING", (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))

    elements.append(t)
    elements.append(Spacer(1, 20))
    elements.append(Paragraph(f"Generated on: {date.today().isoformat()}", styles["Normal"]))

    doc.build(elements)
    output.seek(0)
    return output


@router.get("/employees")
def get_employee_report(
    format: str = Query("json", pattern="^(json|pdf|excel)$"),
    department_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Generate employee report in JSON, PDF, or Excel format."""
    data = _get_employee_report_data(db, department_id)

    if format == "json":
        return {"data": data, "total": len(data)}
    elif format == "excel":
        output = _generate_excel(data, "Employee Report")
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=employee_report_{date.today()}.xlsx"},
        )
    elif format == "pdf":
        output = _generate_pdf(data, "Employee Report")
        return StreamingResponse(
            output,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=employee_report_{date.today()}.pdf"},
        )


@router.get("/attendance")
def get_attendance_report(
    format: str = Query("json", pattern="^(json|pdf|excel)$"),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    department_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Generate attendance report in JSON, PDF, or Excel format."""
    data = _get_attendance_report_data(db, start_date, end_date, department_id)

    if format == "json":
        return {"data": data, "total": len(data)}
    elif format == "excel":
        output = _generate_excel(data, "Attendance Report")
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=attendance_report_{date.today()}.xlsx"},
        )
    elif format == "pdf":
        output = _generate_pdf(data, "Attendance Report")
        return StreamingResponse(
            output,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=attendance_report_{date.today()}.pdf"},
        )


@router.get("/leaves")
def get_leave_report(
    format: str = Query("json", pattern="^(json|pdf|excel)$"),
    status_filter: Optional[str] = Query(None, alias="status"),
    department_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Generate leave report in JSON, PDF, or Excel format."""
    data = _get_leave_report_data(db, status_filter, department_id)

    if format == "json":
        return {"data": data, "total": len(data)}
    elif format == "excel":
        output = _generate_excel(data, "Leave Report")
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=leave_report_{date.today()}.xlsx"},
        )
    elif format == "pdf":
        output = _generate_pdf(data, "Leave Report")
        return StreamingResponse(
            output,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=leave_report_{date.today()}.pdf"},
        )
