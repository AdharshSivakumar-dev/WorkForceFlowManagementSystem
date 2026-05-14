from pydantic import BaseModel, ConfigDict
from typing import Optional, List
import uuid
from datetime import datetime


class AttritionDatasetResponse(BaseModel):
    id: uuid.UUID
    uploaded_by: uuid.UUID
    filename: str
    total_records: int
    processed_records: int
    status: str
    error_message: Optional[str] = None
    failed_records: Optional[List[dict]] = None
    uploaded_at: datetime
    uploader_name: Optional[str] = None

    class Config:
        from_attributes = True


class AttritionPredictionResponse(BaseModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    employee_identifier: str
    employee_name: Optional[str] = None
    department: Optional[str] = None
    risk_level: str
    risk_score: float
    risk_percentage: float
    confidence_score: float
    feature_importance: Optional[dict] = None
    predicted_at: datetime

    class Config:
        from_attributes = True


class AttritionDashboard(BaseModel):
    total_predictions: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    department_summary: List[dict]
    recent_datasets: List[AttritionDatasetResponse]


class AttritionAlertResponse(BaseModel):
    id: uuid.UUID
    prediction_id: uuid.UUID
    employee_identifier: str
    employee_name: Optional[str] = None
    risk_level: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HRInterventionCreate(BaseModel):
    prediction_id: uuid.UUID
    employee_identifier: str
    intervention_type: str
    notes: Optional[str] = None


class HRInterventionResponse(BaseModel):
    id: uuid.UUID
    prediction_id: uuid.UUID
    hr_user_id: uuid.UUID
    employee_identifier: str
    employee_name: Optional[str] = None
    intervention_type: str
    notes: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AttritionPredictionListResponse(BaseModel):
    predictions: List[AttritionPredictionResponse]
    total: int
    page: int
    page_size: int
