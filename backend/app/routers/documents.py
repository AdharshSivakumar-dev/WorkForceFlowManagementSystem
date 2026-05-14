import os
import uuid
import mimetypes
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.document import Document
from app.schemas.document import DocumentResponse, DocumentListResponse
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/documents", tags=["Documents"])

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".txt", ".csv", ".json", ".xml",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg",
    ".mp4", ".mp3", ".zip", ".rar",
}


@router.get("", response_model=DocumentListResponse)
def get_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all documents with pagination."""
    query = db.query(Document)

    if category:
        query = query.filter(Document.category == category)
    if search:
        query = query.filter(Document.original_name.ilike(f"%{search}%"))

    total = query.count()
    docs = query.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    doc_responses = []
    for doc in docs:
        user = db.query(User).filter(User.id == doc.uploaded_by).first()
        doc_responses.append(DocumentResponse(
            id=doc.id,
            uploaded_by=doc.uploaded_by,
            filename=doc.filename,
            original_name=doc.original_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            category=doc.category,
            created_at=doc.created_at,
            uploaded_by_name=user.full_name if user else None,
        ))

    return DocumentListResponse(documents=doc_responses, total=total, page=page, page_size=page_size)


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    category: str = "general",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a document."""
    # Validate file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' is not allowed. Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    # Read file content
    content = await file.read()

    # Validate file size
    max_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds maximum of {settings.MAX_FILE_SIZE_MB}MB",
        )

    # Generate unique filename
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_name)

    # Save file
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(content)

    # Create database record
    doc = Document(
        uploaded_by=current_user.id,
        filename=unique_name,
        original_name=file.filename,
        file_type=file.content_type or mimetypes.guess_type(file.filename)[0] or "application/octet-stream",
        file_size=len(content),
        file_path=file_path,
        category=category,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    log_activity(db, current_user.id, f"Uploaded document: {file.filename}", "document", doc.id)

    return DocumentResponse(
        id=doc.id,
        uploaded_by=doc.uploaded_by,
        filename=doc.filename,
        original_name=doc.original_name,
        file_type=doc.file_type,
        file_size=doc.file_size,
        category=doc.category,
        created_at=doc.created_at,
        uploaded_by_name=current_user.full_name,
    )


@router.get("/{document_id}/download")
def download_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Download a document."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")

    return FileResponse(
        path=doc.file_path,
        filename=doc.original_name,
        media_type=doc.file_type,
    )


@router.get("/{document_id}/preview")
def preview_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Preview a document (inline display)."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")

    return FileResponse(
        path=doc.file_path,
        media_type=doc.file_type,
        headers={"Content-Disposition": f"inline; filename={doc.original_name}"},
    )


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a document."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Only uploader or admin can delete
    if str(doc.uploaded_by) != str(current_user.id) and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own documents")

    # Delete file from disk
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    log_activity(db, current_user.id, f"Deleted document: {doc.original_name}", "document", doc.id)

    db.delete(doc)
    db.commit()

    return {"message": "Document deleted successfully"}
