from sqlalchemy.orm import Session
from app.models.notification import Notification
import uuid

def create_notification(
    db: Session,
    user_id: str,
    title: str,
    message: str,
    type: str = "info",
    link: str = None
):
    """Create a new in-app notification for a user."""
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        type=type,
        link=link,
        is_read=False
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification
