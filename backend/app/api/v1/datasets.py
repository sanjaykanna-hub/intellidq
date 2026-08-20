"""
Dataset API route handlers.

Responsible for:
- Uploading/ingesting data files
- Listing user datasets
- Retrieving dataset metadata and version schemas
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.database_models import User
from app.schemas.dataset import (
    DatasetResponse,
    DatasetDetailResponse,
    DatasetVersionDetailResponse,
    DatasetRenameRequest,
)
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.post(
    "/upload",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a new dataset",
)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str = Form(..., min_length=1, max_length=255),
    description: Optional[str] = Form(None, max_length=1000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    """
    Ingest a new data file (CSV or XLSX).

    - **file**: CSV or Excel file (max 100MB)
    - **name**: Descriptive name for the dataset
    - **description**: Optional text describing the dataset

    Ingestion performs file type verification, schema analysis, and basic
    column profiling synchronously.
    """
    service = DatasetService(db)
    return await service.upload_dataset(
        user=current_user,
        file=file,
        name=name,
        description=description,
    )


@router.get(
    "",
    response_model=List[DatasetResponse],
    summary="List all datasets",
)
async def list_datasets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[DatasetResponse]:
    """Retrieve all datasets belonging to the current user."""
    service = DatasetService(db)
    return await service.get_datasets(user=current_user)


@router.get(
    "/{dataset_id}",
    response_model=DatasetDetailResponse,
    summary="Get dataset details",
)
async def get_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetDetailResponse:
    """
    Retrieve dataset metadata and version history.
    Validates ownership of the dataset.
    """
    service = DatasetService(db)
    return await service.get_dataset(dataset_id=dataset_id, user=current_user)


@router.get(
    "/{dataset_id}/versions/{version_id}",
    response_model=DatasetVersionDetailResponse,
    summary="Get dataset version details and schema",
)
async def get_version(
    dataset_id: int,
    version_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetVersionDetailResponse:
    """
    Retrieve detailed schema columns and basic profiling stats
    for a specific dataset version.
    """
    service = DatasetService(db)
    return await service.get_version_detail(
        dataset_id=dataset_id,
        version_id=version_id,
        user=current_user,
    )


@router.post(
    "/{dataset_id}/versions",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a new version of an existing dataset",
)
async def upload_version(
    dataset_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    """Ingest a new version file for an existing dataset."""
    service = DatasetService(db)
    return await service.upload_dataset_version(
        user=current_user,
        dataset_id=dataset_id,
        file=file,
    )


@router.patch(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Rename a dataset",
)
async def rename_dataset(
    dataset_id: int,
    payload: DatasetRenameRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    """Rename an existing dataset."""
    service = DatasetService(db)
    return await service.rename_dataset(
        user=current_user,
        dataset_id=dataset_id,
        new_name=payload.name,
    )


@router.delete(
    "/{dataset_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Archive/delete a dataset",
)
async def delete_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete/archive an existing dataset."""
    service = DatasetService(db)
    await service.delete_dataset(
        user=current_user,
        dataset_id=dataset_id,
    )

