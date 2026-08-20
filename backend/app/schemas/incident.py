from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, Dict, Any

class IncidentResponse(BaseModel):
    id: int
    dataset_id: int
    dataset_version_id: Optional[int] = None
    incident_type: str
    severity: str
    status: str
    title: str
    description: str
    evidence: Dict[str, Any]
    impact: Optional[str] = None
    resolution: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    assigned_to: Optional[int] = None
    created_by: Optional[int] = None
    
    # Optional field populated on-the-fly for UI table displaying
    dataset_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class IncidentUpdateRequest(BaseModel):
    status: str
    resolution: Optional[str] = None
