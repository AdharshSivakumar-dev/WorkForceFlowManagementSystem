from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import Optional, List, Dict
from app.core.database import get_db, SessionLocal
from app.core.dependencies import get_current_user
from app.core.security import decode_token
from app.models.user import User
from app.models.activity import Activity
from app.schemas.activity import ActivityResponse, ActivityListResponse

router = APIRouter(prefix="/api/activities", tags=["Activities"])

# WebSocket connections for live activity feed
activity_connections: Dict[str, WebSocket] = {}


@router.get("", response_model=ActivityListResponse)
def get_activities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    entity_type: Optional[str] = None,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get activity feed with filters."""
    query = db.query(Activity)

    if entity_type:
        query = query.filter(Activity.entity_type == entity_type)
    if user_id:
        query = query.filter(Activity.user_id == user_id)

    total = query.count()
    activities = query.order_by(Activity.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    act_responses = []
    for act in activities:
        user = db.query(User).filter(User.id == act.user_id).first()
        act_responses.append(ActivityResponse(
            id=act.id,
            user_id=act.user_id,
            action=act.action,
            entity_type=act.entity_type,
            entity_id=act.entity_id,
            metadata_json=act.metadata_json,
            created_at=act.created_at,
            user_name=user.full_name if user else None,
            user_avatar=user.avatar_url if user else None,
        ))

    return ActivityListResponse(
        activities=act_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.websocket("/ws/{token}")
async def activity_feed_ws(websocket: WebSocket, token: str):
    """WebSocket endpoint for live activity feed."""
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4001)
        return

    user_id = payload.get("sub")
    if not user_id:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    activity_connections[user_id] = websocket

    try:
        while True:
            # Keep connection alive by receiving pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        activity_connections.pop(user_id, None)
    except Exception:
        activity_connections.pop(user_id, None)
