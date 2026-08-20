from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List, Dict, Any

class AnalysisRequest(BaseModel):
    version_id: int
    detect_anomalies: bool = True
    detect_drift: bool = True
    reference_version_id: Optional[int] = None
    missing_threshold: float = Field(default=0.20, ge=0.0, le=1.0)

class AnalysisJobResponse(BaseModel):
    id: int
    dataset_version_id: int
    job_type: str
    status: str
    parameters: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class QualityResultResponse(BaseModel):
    id: int
    analysis_job_id: int
    dataset_version_id: int
    overall_score: float
    completeness_score: float
    validity_score: float
    consistency_score: float
    uniqueness_score: float
    freshness_score: float
    distribution_health_score: float
    ml_readiness_score: float
    weights: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class QualityIssueResponse(BaseModel):
    id: int
    quality_result_id: int
    column_name: Optional[str] = None
    issue_type: str
    severity: str
    title: str
    description: str
    evidence: Dict[str, Any]
    affected_rows: Optional[int] = None
    affected_pct: Optional[float] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class AnomalyResultResponse(BaseModel):
    id: int
    analysis_job_id: int
    dataset_version_id: int
    algorithm: str
    algorithm_parameters: Dict[str, Any]
    anomaly_count: int
    anomaly_pct: float
    anomaly_indices: List[int]
    scores: Dict[str, float]
    features_used: List[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DriftResultResponse(BaseModel):
    id: int
    analysis_job_id: int
    reference_version_id: int
    current_version_id: int
    column_name: Optional[str] = None
    drift_type: str
    test_used: str
    statistic: Optional[float] = None
    p_value: Optional[float] = None
    drift_magnitude: Optional[float] = None
    drift_detected: bool
    severity: str
    evidence: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class RecommendationResponse(BaseModel):
    id: int
    quality_result_id: int
    issue_type: str
    severity: str
    title: str
    description: str
    action: str
    reason: str
    evidence: Dict[str, Any]
    priority: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
