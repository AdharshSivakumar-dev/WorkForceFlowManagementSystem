import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
import logging

logger = logging.getLogger(__name__)

# Expected columns in the uploaded dataset
EXPECTED_COLUMNS = {
    "required": ["EmployeeID"],
    "features": [
        "Age", "MonthlyIncome", "YearsAtCompany", "TotalWorkingYears",
        "NumCompaniesWorked", "DistanceFromHome", "JobSatisfaction",
        "EnvironmentSatisfaction", "WorkLifeBalance", "OverTime",
        "YearsSinceLastPromotion", "TrainingTimesLastYear",
    ],
    "optional": ["Department", "EmployeeName", "Attrition"],
}


def validate_dataset(df: pd.DataFrame) -> tuple:
    """Validate the uploaded dataset and return (cleaned_df, is_valid, errors, warnings, failed_records)."""
    errors = []
    warnings = []
    failed_records = []
    cleaned_df = df.copy()

    # Check for EmployeeID or EmployeeNumber
    id_col = None
    if "EmployeeID" in df.columns:
        id_col = "EmployeeID"
    elif "EmployeeNumber" in df.columns:
        id_col = "EmployeeNumber"

    if not id_col:
        warnings.append("No EmployeeID column found. Using row index as identifier.")
    else:
        # Handle duplicates
        duplicates = cleaned_df[cleaned_df.duplicated(subset=[id_col], keep='first')]
        if not duplicates.empty:
            warnings.append(f"Found {len(duplicates)} duplicate employee records based on {id_col}. Duplicates have been skipped.")
            for _, row in duplicates.iterrows():
                failed_records.append({
                    "employee_identifier": str(row[id_col]),
                    "reason": "Duplicate record",
                })
            cleaned_df = cleaned_df.drop_duplicates(subset=[id_col], keep='first')

    # Check for minimum features
    available_features = [col for col in EXPECTED_COLUMNS["features"] if col in cleaned_df.columns]
    if len(available_features) < 3:
        errors.append(f"Dataset must contain at least 3 of the expected feature columns: {', '.join(EXPECTED_COLUMNS['features'])}")

    if len(cleaned_df) < 5:
        errors.append("Dataset must contain at least 5 unique records after deduplication")

    if cleaned_df.empty:
        errors.append("Dataset is empty after deduplication")

    return cleaned_df, len(errors) == 0, errors, warnings, failed_records


def predict_attrition(df: pd.DataFrame) -> list:
    """Run attrition prediction on the dataset and return results."""
    results = []

    # Get employee identifier
    if "EmployeeID" in df.columns:
        id_col = "EmployeeID"
    elif "EmployeeNumber" in df.columns:
        id_col = "EmployeeNumber"
    else:
        df["EmployeeID"] = [f"EMP-{i+1}" for i in range(len(df))]
        id_col = "EmployeeID"

    # Get available feature columns
    feature_cols = [col for col in EXPECTED_COLUMNS["features"] if col in df.columns]
    df_features = pd.DataFrame(index=df.index)

    # Prepare features with robust encoding
    for col in feature_cols:
        # Try to convert to numeric, coerce errors to NaN
        numeric_series = pd.to_numeric(df[col], errors="coerce")
        
        if numeric_series.isna().all() or df[col].dtype == "object":
            # It's categorical or has many non-numeric values (e.g. "Yes", "No")
            le = LabelEncoder()
            # Ensure everything is string before encoding
            clean_strings = df[col].astype(str).fillna("Unknown")
            df_features[col] = le.fit_transform(clean_strings).astype(float)
        else:
            # It's mostly numeric, fill NaNs with 0
            df_features[col] = numeric_series.fillna(0).astype(float)

    # Check if we have actual attrition labels for training
    has_labels = "Attrition" in df.columns
    if has_labels:
        # Clean labels carefully
        labels_raw = df["Attrition"].astype(str).str.strip().str.capitalize()
        labels = labels_raw.map({
            "Yes": 1, "No": 0, 
            "1": 1, "0": 0, 
            "True": 1, "False": 0,
            "1.0": 1, "0.0": 0
        }).fillna(0).astype(int)

        try:
            # Train a simple model
            model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10)
            model.fit(df_features.values, labels.values)

            # Predict probabilities
            probabilities = model.predict_proba(df_features.values)
            if probabilities.shape[1] > 1:
                risk_scores = probabilities[:, 1]
            else:
                risk_scores = probabilities[:, 0]

            # Get feature importance
            feature_importance = dict(zip(feature_cols, model.feature_importances_.tolist()))
        except Exception as e:
            logger.error(f"Training failed: {e}")
            # Fallback to heuristic
            risk_scores = _heuristic_scoring(df_features, feature_cols)
            feature_importance = {col: 1.0 / len(feature_cols) for col in feature_cols}
    else:
        # Use heuristic scoring when no labels are available
        risk_scores = _heuristic_scoring(df_features, feature_cols)
        feature_importance = {col: 1.0 / len(feature_cols) for col in feature_cols}

    # Build results
    for idx in range(len(df)):
        score = float(risk_scores[idx])
        # Normalize score to 0-1 range
        score = max(0.0, min(1.0, score))

        # Categorize risk
        if score >= 0.65:
            risk_level = "high"
        elif score >= 0.35:
            risk_level = "medium"
        else:
            risk_level = "low"

        emp_id = str(df[id_col].iloc[idx])
        
        # Robust name lookup
        name_col = next((c for c in ["EmployeeName", "Employee Name", "Name", "Full Name", "FullName"] if c in df.columns), None)
        emp_name = str(df[name_col].iloc[idx]) if name_col else None
        
        # Robust department lookup
        dept_col = next((c for c in ["Department", "Dept", "BusinessUnit", "Unit"] if c in df.columns), None)
        department = str(df[dept_col].iloc[idx]) if dept_col else None

        # Calculate confidence score (distance from decision boundary 0.5)
        # Closer to 0 or 1 means higher confidence. 0.5 means low confidence.
        confidence = abs(score - 0.5) * 2.0  # Scales from 0.0 to 1.0

        results.append({
            "employee_identifier": emp_id,
            "employee_name": emp_name,
            "department": department,
            "risk_level": risk_level,
            "risk_score": round(score, 4),
            "risk_percentage": round(score * 100, 2),
            "confidence_score": round(confidence, 4),
            "feature_importance": {k: round(v, 4) for k, v in sorted(feature_importance.items(), key=lambda x: -x[1])[:5]},
        })

    return results


def _heuristic_scoring(df_features: pd.DataFrame, feature_cols: list) -> np.ndarray:
    """Calculate heuristic attrition risk scores when no labels are available."""
    scores = np.zeros(len(df_features))
    
    # Weights for risk factors
    weights = {
        "Age": -0.05,
        "MonthlyIncome": -0.15,
        "YearsAtCompany": -0.12,
        "TotalWorkingYears": -0.08,
        "NumCompaniesWorked": 0.10,
        "DistanceFromHome": 0.08,
        "JobSatisfaction": -0.15,
        "EnvironmentSatisfaction": -0.10,
        "WorkLifeBalance": -0.10,
        "OverTime": 0.12,
        "YearsSinceLastPromotion": 0.10,
        "TrainingTimesLastYear": -0.05,
    }

    for col in feature_cols:
        if col in df_features.columns:
            # Ensure numeric
            values = pd.to_numeric(df_features[col], errors="coerce").fillna(0).values
            
            # Normalize to 0-1
            min_val, max_val = values.min(), values.max()
            if max_val > min_val:
                normalized = (values - min_val) / (max_val - min_val)
            else:
                normalized = np.zeros_like(values)

            weight = weights.get(col, 0.0)
            if weight < 0:
                scores += (1 - normalized) * abs(weight)
            else:
                scores += normalized * weight

    # Normalize final scores to 0-1
    min_s, max_s = scores.min(), scores.max()
    if max_s > min_s:
        scores = (scores - min_s) / (max_s - min_s)
    else:
        scores = np.full_like(scores, 0.5)

    return scores
