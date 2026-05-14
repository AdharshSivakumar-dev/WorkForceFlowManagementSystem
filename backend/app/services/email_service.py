import logging
from typing import Optional
from uuid import UUID
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session
from pathlib import Path
from app.core.config import settings
from app.models.email_log import EmailLog
from app.services.notification_service import create_notification

logger = logging.getLogger(__name__)

# Set up Jinja2 template environment
template_dir = Path(__file__).parent.parent / "templates" / "emails"
jinja_env = Environment(
    loader=FileSystemLoader(str(template_dir)),
    autoescape=select_autoescape(["html"]),
)


def send_email(
    db: Session,
    to_email: str,
    subject: str,
    template_name: str,
    template_data: dict,
    user_id: Optional[UUID] = None,
) -> bool:
    """Send an email using Gmail SMTP with app password."""
    email_log = EmailLog(
        user_id=user_id,
        to_email=to_email,
        subject=subject,
        template_name=template_name,
        status="pending",
    )
    db.add(email_log)

    try:
        # Render template
        template = jinja_env.get_template(f"{template_name}.html")
        html_content = template.render(**template_data, app_name=settings.APP_NAME)

        # Create message
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_EMAIL}>"
        msg["To"] = to_email

        html_part = MIMEText(html_content, "html")
        msg.attach(html_part)

        # Send via SMTP
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_EMAIL, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_EMAIL, to_email, msg.as_string())

        email_log.status = "sent"
        db.commit()
        logger.info(f"Email sent successfully to {to_email}: {subject}")
        return True

    except Exception as e:
        email_log.status = "failed"
        email_log.error_message = str(e)[:500]
        db.commit()
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False


def send_welcome_email(db: Session, user_email: str, user_name: str, user_id: UUID) -> bool:
    """Send welcome email after registration."""
    success = send_email(
        db=db,
        to_email=user_email,
        subject=f"Welcome to {settings.APP_NAME}!",
        template_name="welcome",
        template_data={"user_name": user_name, "login_url": f"{settings.APP_URL}/login"},
        user_id=user_id,
    )
    if success:
        create_notification(
            db, user_id, 
            "Welcome aboard!",
            f"Welcome to {settings.APP_NAME}. Your account has been successfully initialized.",
            "info",
            "/dashboard"
        )
    return success


def send_password_reset_email(db: Session, user_email: str, user_name: str, reset_token: str, user_id: UUID) -> bool:
    """Send password reset email with token."""
    success = send_email(
        db=db,
        to_email=user_email,
        subject=f"{settings.APP_NAME} - Password Reset Request",
        template_name="password_reset",
        template_data={
            "user_name": user_name,
            "reset_token": reset_token,
            "reset_url": f"{settings.APP_URL}/reset-password/{reset_token}",
            "expiry_minutes": 15,
        },
        user_id=user_id,
    )
    if success:
        create_notification(
            db, user_id, 
            "Password Reset Requested",
            "A password reset link has been sent to your email address.",
            "security",
            "/profile"
        )
    return success


def send_leave_status_email(
    db: Session, user_email: str, user_name: str, leave_type: str,
    status: str, admin_remarks: str, user_id: UUID
) -> bool:
    """Send leave approval/rejection email."""
    success = send_email(
        db=db,
        to_email=user_email,
        subject=f"{settings.APP_NAME} - Leave Request {status.capitalize()}",
        template_name="leave_approval",
        template_data={
            "user_name": user_name,
            "leave_type": leave_type,
            "status": status,
            "admin_remarks": admin_remarks or "No remarks provided.",
        },
        user_id=user_id,
    )
    if success:
        create_notification(
            db, user_id, 
            f"Leave Request {status.capitalize()}",
            f"Your request for {leave_type} has been {status}. Remarks: {admin_remarks or 'None'}",
            "leave",
            "/leaves"
        )
    return success


def send_employee_update_email(
    db: Session, user_email: str, user_name: str, update_details: str, user_id: UUID
) -> bool:
    """Send email about employee profile updates."""
    success = send_email(
        db=db,
        to_email=user_email,
        subject=f"{settings.APP_NAME} - Profile Update Notification",
        template_name="employee_update",
        template_data={"user_name": user_name, "update_details": update_details},
        user_id=user_id,
    )
    if success:
        create_notification(
            db, user_id, 
            "Profile Updated",
            "Your employee profile has been updated by HR. Details: " + update_details[:50] + "...",
            "info",
            "/profile"
        )
    return success
