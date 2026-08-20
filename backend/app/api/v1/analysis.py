from typing import List, Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.exceptions import NotFoundException, ForbiddenException
from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.database_models import (
    User, Dataset, DatasetVersion, QualityResult, QualityIssue, AnomalyResult, DriftResult, Recommendation
)
from app.repositories.dataset_repository import DatasetRepository
from app.schemas.analysis import (
    AnalysisRequest, AnalysisJobResponse, QualityResultResponse, QualityIssueResponse,
    AnomalyResultResponse, DriftResultResponse, RecommendationResponse
)
from app.services.analysis_service import AnalysisService

router = APIRouter(prefix="/datasets", tags=["Analysis"])

async def _verify_dataset_ownership(dataset_id: int, user_id: int, db: AsyncSession) -> Dataset:
    repo = DatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise NotFoundException(f"Dataset with ID {dataset_id} not found.")
    if dataset.user_id != user_id:
        raise ForbiddenException("Access to this dataset is forbidden.")
    return dataset


@router.post("/{id}/analyze", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def analyze_dataset(
    id: int,
    payload: AnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> AnalysisJobResponse:
    """
    Trigger analysis (profiling, quality metrics, anomalies, and drift) on a dataset version.
    """
    await _verify_dataset_ownership(id, current_user.id, db)
    service = AnalysisService(db)
    job = await service.run_analysis(
        user=current_user,
        dataset_id=id,
        version_id=payload.version_id,
        detect_anomalies=payload.detect_anomalies,
        detect_drift=payload.detect_drift,
        reference_version_id=payload.reference_version_id,
        missing_threshold=payload.missing_threshold
    )
    return job


@router.get("/{id}/quality", response_model=QualityResultResponse)
async def get_quality(
    id: int,
    version_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> QualityResultResponse:
    """Get the latest quality result for a dataset version."""
    await _verify_dataset_ownership(id, current_user.id, db)
    repo = DatasetRepository(db)
    
    if not version_id:
        version = await repo.get_latest_version(id)
        if not version:
            raise NotFoundException("No versions found for this dataset.")
        version_id = version.id

    stmt = select(QualityResult).where(QualityResult.dataset_version_id == version_id).order_by(desc(QualityResult.created_at)).limit(1)
    res = await db.execute(stmt)
    q_res = res.scalar_one_or_none()
    if not q_res:
        raise NotFoundException(f"No quality analysis results found for version {version_id}.")
    return q_res


@router.get("/{id}/quality/history", response_model=List[QualityResultResponse])
async def get_quality_history(
    id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[QualityResultResponse]:
    """Get historical quality scores for trend analysis."""
    await _verify_dataset_ownership(id, current_user.id, db)
    stmt = (
        select(QualityResult)
        .join(DatasetVersion)
        .where(DatasetVersion.dataset_id == id)
        .order_by(desc(QualityResult.created_at))
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.get("/{id}/quality/issues", response_model=List[QualityIssueResponse])
async def get_quality_issues(
    id: int,
    version_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[QualityIssueResponse]:
    """Get all quality issues for the latest or specified analysis."""
    await _verify_dataset_ownership(id, current_user.id, db)
    repo = DatasetRepository(db)
    
    if not version_id:
        version = await repo.get_latest_version(id)
        if not version:
            raise NotFoundException("No versions found for this dataset.")
        version_id = version.id

    stmt = select(QualityIssue).join(QualityResult).where(QualityResult.dataset_version_id == version_id)
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.get("/{id}/anomalies", response_model=AnomalyResultResponse)
async def get_anomalies(
    id: int,
    version_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> AnomalyResultResponse:
    """Get anomaly detection results for a dataset version."""
    await _verify_dataset_ownership(id, current_user.id, db)
    repo = DatasetRepository(db)
    
    if not version_id:
        version = await repo.get_latest_version(id)
        if not version:
            raise NotFoundException("No versions found for this dataset.")
        version_id = version.id

    stmt = select(AnomalyResult).where(AnomalyResult.dataset_version_id == version_id).order_by(desc(AnomalyResult.created_at)).limit(1)
    res = await db.execute(stmt)
    a_res = res.scalar_one_or_none()
    if not a_res:
        raise NotFoundException(f"No anomaly results found for version {version_id}. Ensure you run an analysis first.")
    return a_res


@router.get("/{id}/drift", response_model=List[DriftResultResponse])
async def get_drift(
    id: int,
    reference_version_id: int = Query(...),
    current_version_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[DriftResultResponse]:
    """Get drift detection results comparing two versions."""
    await _verify_dataset_ownership(id, current_user.id, db)
    repo = DatasetRepository(db)
    
    if not current_version_id:
        version = await repo.get_latest_version(id)
        if not version:
            raise NotFoundException("No versions found for this dataset.")
        current_version_id = version.id

    stmt = select(DriftResult).where(
        DriftResult.reference_version_id == reference_version_id,
        DriftResult.current_version_id == current_version_id
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.get("/{id}/recommendations", response_model=List[RecommendationResponse])
async def get_recommendations(
    id: int,
    version_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[RecommendationResponse]:
    """Get recommended actions for resolving data quality issues."""
    await _verify_dataset_ownership(id, current_user.id, db)
    repo = DatasetRepository(db)
    
    if not version_id:
        version = await repo.get_latest_version(id)
        if not version:
            raise NotFoundException("No versions found for this dataset.")
        version_id = version.id

    stmt = select(Recommendation).join(QualityResult).where(QualityResult.dataset_version_id == version_id).order_by(Recommendation.priority)
    res = await db.execute(stmt)
    return list(res.scalars().all())
