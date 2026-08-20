"""
Dataset service — coordinates file ingestion, schema profiling, and lineage events.
"""
from typing import List, Optional, Tuple
import os
import structlog
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, ForbiddenException, ValidationException
from app.repositories.dataset_repository import DatasetRepository
from app.services.file_validator import FileValidator
from app.models.database_models import Dataset, DatasetVersion, LineageEvent, User
from app.schemas.dataset import DatasetResponse, DatasetDetailResponse, DatasetVersionDetailResponse

logger = structlog.get_logger(__name__)


class DatasetService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = DatasetRepository(db)

    async def get_datasets(self, user: User) -> List[DatasetResponse]:
        """Get all active datasets owned by this user."""
        datasets = await self.repo.get_user_datasets(user.id)
        return [DatasetResponse.model_validate(d) for d in datasets]

    async def get_dataset(self, dataset_id: int, user: User) -> DatasetDetailResponse:
        """Get dataset details, validating ownership."""
        dataset = await self.repo.get_by_id(dataset_id)
        if not dataset:
            raise NotFoundException(f"Dataset with ID {dataset_id} not found.")
        if dataset.user_id != user.id:
            raise ForbiddenException("Access to this dataset is forbidden.")

        # Eagerly load versions
        versions = await self.repo.get_dataset_versions(dataset_id)
        dataset.versions = versions
        
        # Load latest version
        latest_version = await self.repo.get_latest_version(dataset_id)
        dataset.latest_version = latest_version

        return DatasetDetailResponse.model_validate(dataset)

    async def upload_dataset(
        self,
        user: User,
        file: UploadFile,
        name: str,
        description: Optional[str] = None,
    ) -> DatasetResponse:
        """
        Ingest an uploaded file, profile it, save it, and register database entities.
        """
        # 1. Validate extension and size
        ext, original_filename = FileValidator.validate_file_metadata(file)

        # 2. Save file temporarily
        temp_path, size_bytes = FileValidator.save_uploaded_file(file, ext)

        try:
            # 3. Validate MIME type using magic bytes
            file_format = "csv" if ext == "csv" else "xlsx"
            FileValidator.validate_mime_type(temp_path)

            # 4. Calculate checksum
            checksum = FileValidator.calculate_checksum(temp_path)

            # 5. Parse and profile schema
            row_count, column_count, columns_data = FileValidator.parse_and_profile_file(
                temp_path, file_format
            )

            # 6. Create Dataset in Database
            dataset = await self.repo.create_dataset(
                user_id=user.id,
                name=name,
                description=description,
            )

            # 7. Create DatasetVersion
            version = await self.repo.create_version(
                dataset_id=dataset.id,
                version_number=1,
                file_path=temp_path,
                original_filename=original_filename,
                file_size_bytes=size_bytes,
                file_format=file_format,
                checksum=checksum,
                created_by=user.id,
                row_count=row_count,
                column_count=column_count,
            )

            # 8. Create columns in db
            await self.repo.create_columns(version.id, columns_data)

            # 9. Create Lineage Event
            lineage = LineageEvent(
                dataset_id=dataset.id,
                dataset_version_id=version.id,
                event_type="upload",
                title="Dataset Ingested",
                description=f"Initial ingestion of dataset. Found {row_count} rows, {column_count} columns.",
                event_metadata={
                    "original_filename": original_filename,
                    "file_size_bytes": size_bytes,
                    "checksum": checksum,
                },
                user_id=user.id,
            )
            self.db.add(lineage)

            logger.info(
                "dataset_ingested",
                dataset_id=dataset.id,
                version_id=version.id,
                rows=row_count,
                cols=column_count,
            )

            dataset.latest_version = version
            return DatasetResponse.model_validate(dataset)

        except Exception as e:
            # Clean up saved file on failure
            if os.path.exists(temp_path):
                os.remove(temp_path)
            logger.error("dataset_ingestion_failed", error=str(e))
            raise

    async def get_version_detail(
        self,
        dataset_id: int,
        version_id: int,
        user: User,
    ) -> DatasetVersionDetailResponse:
        """Get full details (including columns) for a specific dataset version."""
        dataset = await self.repo.get_by_id(dataset_id)
        if not dataset:
            raise NotFoundException(f"Dataset with ID {dataset_id} not found.")
        if dataset.user_id != user.id:
            raise ForbiddenException("Access to this dataset is forbidden.")

        version = await self.repo.get_version_by_id(version_id)
        if not version or version.dataset_id != dataset_id:
            raise NotFoundException(f"Dataset version {version_id} not found for this dataset.")

        # Compute on-the-fly EDA stats
        from app.services.quality_service import QualityService
        try:
            df = QualityService.load_df(version)
            missing = {str(col): int(df[col].isna().sum()) for col in df.columns}
            
            numerical_cols = [c.name for c in version.columns if c.inferred_type == "numerical"]
            corr_matrix = {}
            if len(numerical_cols) > 1:
                # Convert to float and fillna
                corr_df = df[numerical_cols].corr().fillna(0.0)
                corr_matrix = corr_df.to_dict()
        except Exception as e:
            logger.warn("on_the_fly_eda_stats_failed", error=str(e))
            missing = {}
            corr_matrix = {}

        resp = DatasetVersionDetailResponse.model_validate(version)
        resp.correlation_matrix = corr_matrix
        resp.missing_values_by_column = missing
        return resp

    async def upload_dataset_version(
        self,
        user: User,
        dataset_id: int,
        file: UploadFile,
    ) -> DatasetResponse:
        """
        Ingest a new version of an existing dataset.
        """
        dataset = await self.repo.get_by_id(dataset_id)
        if not dataset:
            raise NotFoundException(f"Dataset with ID {dataset_id} not found.")
        if dataset.user_id != user.id:
            raise ForbiddenException("Access to this dataset is forbidden.")

        ext, original_filename = FileValidator.validate_file_metadata(file)
        temp_path, size_bytes = FileValidator.save_uploaded_file(file, ext)

        try:
            file_format = "csv" if ext == "csv" else "xlsx"
            FileValidator.validate_mime_type(temp_path)
            checksum = FileValidator.calculate_checksum(temp_path)
            row_count, column_count, columns_data = FileValidator.parse_and_profile_file(
                temp_path, file_format
            )

            # Determine next version number
            latest_version = await self.repo.get_latest_version(dataset_id)
            next_version_num = (latest_version.version_number + 1) if latest_version else 1

            version = await self.repo.create_version(
                dataset_id=dataset_id,
                version_number=next_version_num,
                file_path=temp_path,
                original_filename=original_filename,
                file_size_bytes=size_bytes,
                file_format=file_format,
                checksum=checksum,
                created_by=user.id,
                row_count=row_count,
                column_count=column_count,
                parent_version_id=latest_version.id if latest_version else None
            )

            await self.repo.create_columns(version.id, columns_data)

            # Create Lineage Event
            lineage = LineageEvent(
                dataset_id=dataset.id,
                dataset_version_id=version.id,
                event_type="upload",
                title=f"Dataset Version v{next_version_num} Ingested",
                description=f"Ingested version v{next_version_num}. Found {row_count} rows, {column_count} columns.",
                event_metadata={
                    "original_filename": original_filename,
                    "file_size_bytes": size_bytes,
                    "checksum": checksum,
                },
                user_id=user.id,
            )
            self.db.add(lineage)

            dataset.latest_version = version
            return DatasetResponse.model_validate(dataset)
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            logger.error("dataset_version_ingestion_failed", error=str(e))
            raise

    async def rename_dataset(self, user: User, dataset_id: int, new_name: str) -> DatasetResponse:
        """Rename a dataset."""
        dataset = await self.repo.get_by_id(dataset_id)
        if not dataset:
            raise NotFoundException(f"Dataset with ID {dataset_id} not found.")
        if dataset.user_id != user.id:
            raise ForbiddenException("Access to this dataset is forbidden.")
        
        dataset.name = new_name.strip()
        await self.db.flush()
        await self.db.refresh(dataset)
        
        latest_version = await self.repo.get_latest_version(dataset_id)
        dataset.latest_version = latest_version
        return DatasetResponse.model_validate(dataset)

    async def delete_dataset(self, user: User, dataset_id: int) -> None:
        """Archive (soft-delete) a dataset."""
        dataset = await self.repo.get_by_id(dataset_id)
        if not dataset:
            raise NotFoundException(f"Dataset with ID {dataset_id} not found.")
        if dataset.user_id != user.id:
            raise ForbiddenException("Access to this dataset is forbidden.")
            
        dataset.status = "archived"
        await self.db.flush()


