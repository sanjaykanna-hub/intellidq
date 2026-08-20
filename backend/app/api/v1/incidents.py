from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.exceptions import NotFoundException, ForbiddenException
from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.database_models import User, Incident, Dataset
from app.schemas.incident import IncidentResponse, IncidentUpdateRequest

router = APIRouter(prefix="/incidents", tags=["Incidents"])

@router.get("", response_model=List[IncidentResponse])
async def list_incidents(
    status_filter: Optional[str] = Query(None, alias="status"),
    severity_filter: Optional[str] = Query(None, alias="severity"),
    dataset_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[IncidentResponse]:
    """Retrieve all incidents belonging to the current user's datasets."""
    stmt = (
        select(Incident, Dataset.name)
        .join(Dataset, Incident.dataset_id == Dataset.id)
        .where(Dataset.user_id == current_user.id)
        .order_by(desc(Incident.created_at))
    )
    
    if status_filter:
        stmt = stmt.where(Incident.status == status_filter.lower())
    if severity_filter:
        stmt = stmt.where(Incident.severity == severity_filter.upper())
    if dataset_id:
        stmt = stmt.where(Incident.dataset_id == dataset_id)

    result = await db.execute(stmt)
    incidents = []
    
    for row in result.all():
        incident_obj, dataset_name = row
        # Parse into schema and inject dataset name
        resp = IncidentResponse.model_validate(incident_obj)
        resp.dataset_name = dataset_name
        incidents.append(resp)
        
    return incidents


@router.get("/{id}", response_model=IncidentResponse)
async def get_incident(
    id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> IncidentResponse:
    """Retrieve a single incident by ID."""
    stmt = (
        select(Incident, Dataset.name)
        .join(Dataset, Incident.dataset_id == Dataset.id)
        .where(Incident.id == id, Dataset.user_id == current_user.id)
    )
    result = await db.execute(stmt)
    row = result.first()
    if not row:
        raise NotFoundException(f"Incident with ID {id} not found.")
        
    incident_obj, dataset_name = row
    resp = IncidentResponse.model_validate(incident_obj)
    resp.dataset_name = dataset_name
    return resp


@router.patch("/{id}", response_model=IncidentResponse)
async def update_incident(
    id: int,
    payload: IncidentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> IncidentResponse:
    """Update status or resolution of an incident."""
    stmt = (
        select(Incident)
        .join(Dataset, Incident.dataset_id == Dataset.id)
        .where(Incident.id == id, Dataset.user_id == current_user.id)
    )
    result = await db.execute(stmt)
    incident = result.scalar_one_or_none()
    if not incident:
        raise NotFoundException(f"Incident with ID {id} not found.")

    incident.status = payload.status.lower()
    if payload.resolution:
        incident.resolution = payload.resolution
        
    if payload.status.lower() == "resolved":
        incident.resolved_at = datetime.now(timezone.utc)
        
    await db.flush()
    await db.refresh(incident)
    
    # Reload with dataset name
    dataset = await db.get(Dataset, incident.dataset_id)
    resp = IncidentResponse.model_validate(incident)

    resp.dataset_name = dataset.name if dataset else None
    
    return resp
