from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class ActivityResponse(BaseModel):
    id: UUID
    user_id: UUID
    action: str
    entity_type: Optional[str] = None
    entity_id: Optional[UUID] = None
    metadata_json: Optional[dict] = None
    created_at: datetime
    user_name: Optional[str] = None
    user_avatar: Optional[str] = None

    class Config:
        from_attributes = True


class ActivityListResponse(BaseModel):
    activities: List[ActivityResponse]
    total: int
    page: int
    page_size: int
