import os
import uuid
import io
import pandas as pd
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Response
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.core.config import settings
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.models.attrition import AttritionDataset, AttritionPrediction, AttritionAlert, HRIntervention
from app.schemas.attrition import (
    AttritionDatasetResponse, AttritionPredictionResponse,
    AttritionDashboard, AttritionPredictionListResponse,
    AttritionAlertResponse, HRInterventionCreate, HRInterventionResponse
)
from app.ml.attrition_model import validate_dataset, predict_attrition
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/attrition", tags=["HR Attrition Prediction"])


@router.post("/upload", response_model=AttritionDatasetResponse)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Upload a CSV/Excel dataset for attrition prediction."""
    # Validate file type
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV and Excel files are supported",
        )

    content = await file.read()

    # Parse file
    try:
        if ext == ".csv":
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse file: {str(e)}",
        )

    # Validate dataset
    cleaned_df, is_valid, errors, warnings, failed_records = validate_dataset(df)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid dataset: {'; '.join(errors)}",
        )

    # Create dataset record
    dataset = AttritionDataset(
        uploaded_by=current_user.id,
        filename=file.filename,
        total_records=len(df),
        status="processing",
        failed_records=failed_records,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    # Run prediction
    try:
        results = predict_attrition(cleaned_df)

        # Store predictions
        for result in results:
            prediction = AttritionPrediction(
                dataset_id=dataset.id,
                employee_identifier=result["employee_identifier"],
                employee_name=result.get("employee_name"),
                department=result.get("department"),
                risk_level=result["risk_level"],
                risk_score=result["risk_score"],
                risk_percentage=result.get("risk_percentage", 0.0),
                confidence_score=result.get("confidence_score", 0.0),
                feature_importance=result.get("feature_importance"),
            )
            db.add(prediction)
            db.flush()

            # Module 4: Automatic High-Risk Alerts
            if result["risk_level"] == "high":
                alert = AttritionAlert(
                    prediction_id=prediction.id,
                    employee_identifier=prediction.employee_identifier,
                    employee_name=prediction.employee_name,
                    risk_level=prediction.risk_level,
                )
                db.add(alert)

        dataset.processed_records = len(results)
        dataset.status = "completed"
        db.commit()

    except Exception as e:
        dataset.status = "failed"
        dataset.error_message = str(e)[:500]
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}",
        )

    log_activity(db, current_user.id, f"Uploaded attrition dataset: {file.filename}", "attrition", dataset.id)

    return AttritionDatasetResponse(
        id=dataset.id,
        uploaded_by=dataset.uploaded_by,
        filename=dataset.filename,
        total_records=dataset.total_records,
        processed_records=dataset.processed_records,
        status=dataset.status,
        uploaded_at=dataset.uploaded_at,
        uploader_name=current_user.full_name,
    )


@router.get("/datasets", response_model=list[AttritionDatasetResponse])
def get_datasets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Get all uploaded datasets."""
    datasets = db.query(AttritionDataset).order_by(AttritionDataset.uploaded_at.desc()).all()
    result = []
    for ds in datasets:
        uploader = db.query(User).filter(User.id == ds.uploaded_by).first()
        result.append(AttritionDatasetResponse(
            id=ds.id,
            uploaded_by=ds.uploaded_by,
            filename=ds.filename,
            total_records=ds.total_records,
            processed_records=ds.processed_records,
            status=ds.status,
            error_message=ds.error_message,
            failed_records=ds.failed_records,
            uploaded_at=ds.uploaded_at,
            uploader_name=uploader.full_name if uploader else None,
        ))
    return result


@router.get("/predictions", response_model=AttritionPredictionListResponse)
def get_predictions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    dataset_id: Optional[str] = None,
    risk_level: Optional[str] = None,
    department: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Get prediction results with filters."""
    query = db.query(AttritionPrediction)

    if dataset_id:
        query = query.filter(AttritionPrediction.dataset_id == dataset_id)
    if risk_level:
        query = query.filter(AttritionPrediction.risk_level == risk_level)
    if department:
        query = query.filter(AttritionPrediction.department == department)
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (AttritionPrediction.employee_identifier.ilike(search_term)) |
            (AttritionPrediction.employee_name.ilike(search_term))
        )

    total = query.count()
    predictions = query.order_by(AttritionPrediction.risk_score.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return AttritionPredictionListResponse(
        predictions=[AttritionPredictionResponse.model_validate(p) for p in predictions],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/dashboard", response_model=AttritionDashboard)
def get_attrition_dashboard(
    dataset_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Get attrition prediction dashboard summary."""
    query = db.query(AttritionPrediction)
    if dataset_id:
        query = query.filter(AttritionPrediction.dataset_id == dataset_id)

    total = query.count()
    high = query.filter(AttritionPrediction.risk_level == "high").count()
    medium = query.filter(AttritionPrediction.risk_level == "medium").count()
    low = query.filter(AttritionPrediction.risk_level == "low").count()

    # Department summary
    dept_summary = []
    departments = db.query(AttritionPrediction.department).distinct().all()
    for (dept,) in departments:
        if dept:
            dept_query = query.filter(AttritionPrediction.department == dept)
            dept_summary.append({
                "department": dept,
                "total": dept_query.count(),
                "high_risk": dept_query.filter(AttritionPrediction.risk_level == "high").count(),
                "medium_risk": dept_query.filter(AttritionPrediction.risk_level == "medium").count(),
                "low_risk": dept_query.filter(AttritionPrediction.risk_level == "low").count(),
                "avg_risk_score": round(db.query(func.avg(AttritionPrediction.risk_score)).filter(
                    AttritionPrediction.department == dept
                ).scalar() or 0, 4),
            })

    # Recent datasets
    recent = db.query(AttritionDataset).order_by(AttritionDataset.uploaded_at.desc()).limit(5).all()
    recent_datasets = []
    for ds in recent:
        uploader = db.query(User).filter(User.id == ds.uploaded_by).first()
        recent_datasets.append(AttritionDatasetResponse(
            id=ds.id,
            uploaded_by=ds.uploaded_by,
            filename=ds.filename,
            total_records=ds.total_records,
            processed_records=ds.processed_records,
            status=ds.status,
            failed_records=ds.failed_records,
            uploaded_at=ds.uploaded_at,
            uploader_name=uploader.full_name if uploader else None,
        ))

    return AttritionDashboard(
        total_predictions=total,
        high_risk_count=high,
        medium_risk_count=medium,
        low_risk_count=low,
        department_summary=dept_summary,
        recent_datasets=recent_datasets,
    )


@router.delete("/datasets/{dataset_id}")
def delete_dataset(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Delete a dataset and its predictions."""
    dataset = db.query(AttritionDataset).filter(AttritionDataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")

    log_activity(db, current_user.id, f"Deleted attrition dataset: {dataset.filename}", "attrition", dataset.id)
    db.delete(dataset)
    db.commit()

    return {"message": "Dataset and predictions deleted successfully"}

# MODULE 7: Export System
@router.get("/export/{dataset_id}")
def export_predictions(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Export predictions to CSV."""
    predictions = db.query(AttritionPrediction).filter(AttritionPrediction.dataset_id == dataset_id).all()
    if not predictions:
        raise HTTPException(status_code=404, detail="No predictions found for this dataset")

    # Create CSV string
    import io
    import csv
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Employee ID", "Name", "Department", "Risk Level", "Risk Score", "Risk %", "Confidence"])
    
    for p in predictions:
        writer.writerow([
            p.employee_identifier,
            p.employee_name or "",
            p.department or "",
            p.risk_level.upper(),
            p.risk_score,
            p.risk_percentage,
            p.confidence_score
        ])
    
    csv_content = output.getvalue()
    log_activity(db, current_user.id, f"Exported prediction report for dataset {dataset_id}", "export", dataset_id)
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=attrition_report_{dataset_id}.csv"}
    )


# MODULE 4: Alerts
@router.get("/alerts", response_model=list[AttritionAlertResponse])
def get_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Get all high-risk alerts."""
    alerts = db.query(AttritionAlert).order_by(AttritionAlert.created_at.desc()).all()
    return alerts

@router.put("/alerts/{alert_id}/read")
def mark_alert_read(
    alert_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Mark an alert as read."""
    alert = db.query(AttritionAlert).filter(AttritionAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_read = True
    db.commit()
    return {"message": "Alert marked as read"}

# MODULE 6: Interventions
@router.post("/interventions", response_model=HRInterventionResponse)
def create_intervention(
    data: HRInterventionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Create a new HR intervention for an employee."""
    # Fetch prediction to get employee name
    prediction = db.query(AttritionPrediction).filter(AttritionPrediction.id == data.prediction_id).first()
    
    intervention = HRIntervention(
        prediction_id=data.prediction_id,
        hr_user_id=current_user.id,
        employee_identifier=data.employee_identifier,
        employee_name=prediction.employee_name if prediction else None,
        intervention_type=data.intervention_type,
        notes=data.notes,
        status="pending"
    )
    db.add(intervention)
    db.commit()
    db.refresh(intervention)
    log_activity(db, current_user.id, f"Initiated {data.intervention_type} intervention for {data.employee_identifier}", "intervention", intervention.id)
    return intervention

@router.get("/interventions", response_model=list[HRInterventionResponse])
def get_interventions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Get all HR interventions."""
    return db.query(HRIntervention).order_by(HRIntervention.created_at.desc()).all()

@router.put("/interventions/{intervention_id}/status")
def update_intervention_status(
    intervention_id: str,
    status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "hr")),
):
    """Update status of an HR intervention."""
    intervention = db.query(HRIntervention).filter(HRIntervention.id == intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=404, detail="Intervention not found")
    intervention.status = status
    db.commit()
    return {"message": "Intervention updated"}

