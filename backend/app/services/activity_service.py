from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.activity import Activity


def log_activity(
    db: Session,
    user_id: UUID,
    action: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[UUID] = None,
    metadata: Optional[dict] = None,
) -> Activity:
    """Log a user activity. Called from all services to track actions."""
    activity = Activity(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_json=metadata,
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return activity
