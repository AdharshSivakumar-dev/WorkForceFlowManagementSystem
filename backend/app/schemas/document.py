from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class DocumentResponse(BaseModel):
    id: UUID
    uploaded_by: UUID
    filename: str
    original_name: str
    file_type: str
    file_size: int
    category: Optional[str] = None
    created_at: datetime
    uploaded_by_name: Optional[str] = None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int
