import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, JSON, Boolean, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base


class AttritionDataset(Base):
    __tablename__ = "attrition_datasets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    total_records = Column(Integer, nullable=False, default=0)
    processed_records = Column(Integer, nullable=False, default=0)
    status = Column(
        SAEnum("uploaded", "processing", "completed", "failed", name="dataset_status_enum", create_type=True),
        nullable=False,
        default="uploaded",
    )
    error_message = Column(String(500), nullable=True)
    failed_records = Column(JSON, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    uploader = relationship("User", foreign_keys=[uploaded_by])
    predictions = relationship("AttritionPrediction", back_populates="dataset", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<AttritionDataset {self.filename}>"


class AttritionPrediction(Base):
    __tablename__ = "attrition_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("attrition_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    employee_identifier = Column(String(100), nullable=False)
    employee_name = Column(String(200), nullable=True)
    department = Column(String(100), nullable=True)
    risk_level = Column(
        SAEnum("high", "medium", "low", name="risk_level_enum", create_type=True),
        nullable=False,
    )
    risk_score = Column(Float, nullable=False)
    risk_percentage = Column(Float, nullable=False, default=0.0)
    confidence_score = Column(Float, nullable=False, default=0.0)
    feature_importance = Column(JSON, nullable=True)
    predicted_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    dataset = relationship("AttritionDataset")
    
    # Relationships for Phase 2
    alerts = relationship("AttritionAlert", back_populates="prediction", cascade="all, delete-orphan")
    interventions = relationship("HRIntervention", back_populates="prediction", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<AttritionPrediction {self.employee_identifier} ({self.risk_level})>"


class AttritionAlert(Base):
    __tablename__ = "attrition_alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prediction_id = Column(UUID(as_uuid=True), ForeignKey("attrition_predictions.id", ondelete="CASCADE"), nullable=False)
    employee_identifier = Column(String, nullable=False)
    employee_name = Column(String, nullable=True)
    risk_level = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)
    is_escalated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    prediction = relationship("AttritionPrediction", back_populates="alerts")


class HRIntervention(Base):
    __tablename__ = "hr_interventions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prediction_id = Column(UUID(as_uuid=True), ForeignKey("attrition_predictions.id", ondelete="CASCADE"), nullable=False)
    hr_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    employee_identifier = Column(String, nullable=False)
    employee_name = Column(String, nullable=True)
    intervention_type = Column(String, nullable=False) # meeting, email, survey
    notes = Column(String, nullable=True)
    status = Column(String, default="pending") # pending, in_progress, completed
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    prediction = relationship("AttritionPrediction", back_populates="interventions")
    hr_user = relationship("User")

    def __repr__(self):
        return f"<HRIntervention {self.employee_identifier} ({self.intervention_type})>"
