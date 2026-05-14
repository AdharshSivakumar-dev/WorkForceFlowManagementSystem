from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class ConversationResponse(BaseModel):
    id: UUID
    participant_1: UUID
    participant_2: UUID
    other_user_name: Optional[str] = None
    other_user_avatar: Optional[str] = None
    other_user_id: Optional[UUID] = None
    last_message: Optional[str] = None
    last_message_time: Optional[datetime] = None
    unread_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    content: str


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    sender_id: UUID
    content: str
    is_read: bool
    created_at: datetime
    sender_name: Optional[str] = None
    sender_avatar: Optional[str] = None

    class Config:
        from_attributes = True


class ConversationCreate(BaseModel):
    participant_id: UUID


class ChatListResponse(BaseModel):
    conversations: List[ConversationResponse]


class MessageListResponse(BaseModel):
    messages: List[MessageResponse]
    total: int
    page: int
    page_size: int
