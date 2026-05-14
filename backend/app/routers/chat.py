import json
from typing import Optional, Dict, Set
from fastapi import APIRouter, Depends, HTTPException, status, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, desc
from app.core.database import get_db, SessionLocal
from app.core.dependencies import get_current_user
from app.core.security import decode_token
from app.models.user import User
from app.models.chat import ChatConversation, ChatMessage
from app.schemas.chat import (
    ConversationResponse, ConversationCreate, MessageCreate,
    MessageResponse, ChatListResponse, MessageListResponse,
)
from app.services.activity_service import log_activity
from app.services.notification_service import create_notification

router = APIRouter(prefix="/api/chat", tags=["Chat"])

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket

    def disconnect(self, user_id: str):
        self.active_connections.pop(user_id, None)

    async def send_to_user(self, user_id: str, message: dict):
        ws = self.active_connections.get(user_id)
        if ws:
            try:
                await ws.send_json(message)
            except Exception:
                self.disconnect(user_id)

    def is_online(self, user_id: str) -> bool:
        return user_id in self.active_connections


manager = ConnectionManager()


def _conversation_to_response(conv: ChatConversation, current_user_id, db: Session) -> ConversationResponse:
    """Convert conversation to response with other user's info."""
    other_user_id = conv.participant_2 if str(conv.participant_1) == str(current_user_id) else conv.participant_1
    other_user = db.query(User).filter(User.id == other_user_id).first()

    # Get last message
    last_msg = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conv.id,
    ).order_by(ChatMessage.created_at.desc()).first()

    # Get unread count
    unread = db.query(func.count(ChatMessage.id)).filter(
        ChatMessage.conversation_id == conv.id,
        ChatMessage.sender_id != current_user_id,
        ChatMessage.is_read == False,
    ).scalar() or 0

    return ConversationResponse(
        id=conv.id,
        participant_1=conv.participant_1,
        participant_2=conv.participant_2,
        other_user_name=other_user.full_name if other_user else None,
        other_user_avatar=other_user.avatar_url if other_user else None,
        other_user_id=other_user_id,
        last_message=last_msg.content if last_msg else None,
        last_message_time=last_msg.created_at if last_msg else None,
        unread_count=unread,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )


@router.get("/conversations", response_model=ChatListResponse)
def get_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all conversations for current user."""
    convs = db.query(ChatConversation).filter(
        or_(
            ChatConversation.participant_1 == current_user.id,
            ChatConversation.participant_2 == current_user.id,
        )
    ).order_by(ChatConversation.updated_at.desc()).all()

    return ChatListResponse(
        conversations=[_conversation_to_response(c, current_user.id, db) for c in convs]
    )


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    req: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create or get existing conversation with another user."""
    if str(req.participant_id) == str(current_user.id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot create conversation with yourself")

    # Check if conversation already exists
    existing = db.query(ChatConversation).filter(
        or_(
            and_(
                ChatConversation.participant_1 == current_user.id,
                ChatConversation.participant_2 == req.participant_id,
            ),
            and_(
                ChatConversation.participant_1 == req.participant_id,
                ChatConversation.participant_2 == current_user.id,
            ),
        )
    ).first()

    if existing:
        return _conversation_to_response(existing, current_user.id, db)

    # Create new conversation
    conv = ChatConversation(
        participant_1=current_user.id,
        participant_2=req.participant_id,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)

    return _conversation_to_response(conv, current_user.id, db)


@router.get("/conversations/{conversation_id}/messages", response_model=MessageListResponse)
def get_messages(
    conversation_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get messages for a conversation."""
    conv = db.query(ChatConversation).filter(
        ChatConversation.id == conversation_id,
        or_(
            ChatConversation.participant_1 == current_user.id,
            ChatConversation.participant_2 == current_user.id,
        ),
    ).first()

    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    # Mark messages as read
    db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.sender_id != current_user.id,
        ChatMessage.is_read == False,
    ).update({"is_read": True})
    db.commit()

    query = db.query(ChatMessage).filter(ChatMessage.conversation_id == conversation_id)
    total = query.count()
    messages = query.order_by(ChatMessage.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    msg_responses = []
    for msg in reversed(messages):  # Reverse to chronological order
        sender = db.query(User).filter(User.id == msg.sender_id).first()
        msg_responses.append(MessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            sender_id=msg.sender_id,
            content=msg.content,
            is_read=msg.is_read,
            created_at=msg.created_at,
            sender_name=sender.full_name if sender else None,
            sender_avatar=sender.avatar_url if sender else None,
        ))

    return MessageListResponse(messages=msg_responses, total=total, page=page, page_size=page_size)


@router.post("/conversations/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def send_message(
    conversation_id: str,
    req: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a message in a conversation (REST fallback)."""
    conv = db.query(ChatConversation).filter(
        ChatConversation.id == conversation_id,
        or_(
            ChatConversation.participant_1 == current_user.id,
            ChatConversation.participant_2 == current_user.id,
        ),
    ).first()

    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    msg = ChatMessage(
        conversation_id=conv.id,
        sender_id=current_user.id,
        content=req.content,
    )
    db.add(msg)
    # conv.updated_at will be updated by SQLAlchemy onupdate trigger
    db.commit()
    db.refresh(msg)

    # Create in-app notification for the recipient
    other_id = str(conv.participant_2) if str(conv.participant_1) == str(current_user.id) else str(conv.participant_1)
    create_notification(
        db, other_id, 
        f"New Message from {current_user.full_name}",
        msg.content[:50] + ("..." if len(msg.content) > 50 else ""),
        "message",
        f"/chat?conv={conv.id}"
    )

    return MessageResponse(
        id=msg.id,
        conversation_id=msg.conversation_id,
        sender_id=msg.sender_id,
        content=msg.content,
        is_read=msg.is_read,
        created_at=msg.created_at,
        sender_name=current_user.full_name,
        sender_avatar=current_user.avatar_url,
    )


# WebSocket endpoint for real-time chat
@router.websocket("/ws/{token}")
async def chat_websocket(websocket: WebSocket, token: str):
    """WebSocket endpoint for real-time messaging."""
    # Authenticate via token
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4001)
        return

    user_id = payload.get("sub")
    if not user_id:
        await websocket.close(code=4001)
        return

    await manager.connect(user_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            action = data.get("action")

            if action == "send_message":
                conversation_id = data.get("conversation_id")
                content = data.get("content")

                if not conversation_id or not content:
                    continue

                db = SessionLocal()
                try:
                    conv = db.query(ChatConversation).filter(
                        ChatConversation.id == conversation_id,
                    ).first()

                    if not conv:
                        continue

                    msg = ChatMessage(
                        conversation_id=conv.id,
                        sender_id=user_id,
                        content=content,
                    )
                    db.add(msg)
                    # conv.updated_at will be updated by SQLAlchemy onupdate trigger
                    db.commit()
                    db.refresh(msg)

                    sender = db.query(User).filter(User.id == user_id).first()
                    
                    # Create in-app notification for recipient
                    other_id = str(conv.participant_2) if str(conv.participant_1) == user_id else str(conv.participant_1)
                    create_notification(
                        db, other_id, 
                        f"New Message from {sender.full_name}",
                        content[:50] + ("..." if len(content) > 50 else ""),
                        "message",
                        f"/chat?conv={conv.id}"
                    )

                    msg_data = {
                        "type": "new_message",
                        "message": {
                            "id": str(msg.id),
                            "conversation_id": str(msg.conversation_id),
                            "sender_id": str(msg.sender_id),
                            "content": msg.content,
                            "is_read": msg.is_read,
                            "created_at": msg.created_at.isoformat(),
                            "sender_name": sender.full_name if sender else None,
                            "sender_avatar": sender.avatar_url if sender else None,
                        },
                    }

                    # Send to sender
                    await manager.send_to_user(user_id, msg_data)

                    # Send to recipient
                    other_id = str(conv.participant_2) if str(conv.participant_1) == user_id else str(conv.participant_1)
                    await manager.send_to_user(other_id, msg_data)

                finally:
                    db.close()

            elif action == "mark_read":
                conversation_id = data.get("conversation_id")
                db = SessionLocal()
                try:
                    db.query(ChatMessage).filter(
                        ChatMessage.conversation_id == conversation_id,
                        ChatMessage.sender_id != user_id,
                        ChatMessage.is_read == False,
                    ).update({"is_read": True})
                    db.commit()
                finally:
                    db.close()

    except WebSocketDisconnect:
        manager.disconnect(user_id)
    except Exception:
        manager.disconnect(user_id)
