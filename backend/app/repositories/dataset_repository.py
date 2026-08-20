"""
Dataset repository — data access layer for Dataset, DatasetVersion, and DatasetColumn models.
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
import structlog

from app.models.database_models import Dataset, DatasetVersion, DatasetColumn

logger = structlog.get_logger(__name__)


class DatasetRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, dataset_id: int) -> Optional[Dataset]:
        """Fetch dataset by ID, eagerly loading versions and columns."""
        result = await self.db.execute(
            select(Dataset)
            .where(Dataset.id == dataset_id)
            .options(selectinload(Dataset.versions))
        )
        return result.scalar_one_or_none()

    async def get_user_datasets(self, user_id: int) -> List[Dataset]:
        """Fetch all active datasets for a user, with their latest version loaded."""
        result = await self.db.execute(
            select(Dataset)
            .where(Dataset.user_id == user_id, Dataset.status == "active")
            .order_by(desc(Dataset.created_at))
        )
        datasets = list(result.scalars().all())

        # Load the latest version for each dataset
        for dataset in datasets:
            latest_version_result = await self.db.execute(
                select(DatasetVersion)
                .where(DatasetVersion.dataset_id == dataset.id)
                .order_by(desc(DatasetVersion.version_number))
                .limit(1)
            )
            dataset.latest_version = latest_version_result.scalar_one_or_none()

        return datasets

    async def create_dataset(
        self,
        user_id: int,
        name: str,
        description: Optional[str] = None,
    ) -> Dataset:
        """Create a new dataset entry."""
        dataset = Dataset(
            user_id=user_id,
            name=name.strip(),
            description=description.strip() if description else None,
            status="active",
        )
        self.db.add(dataset)
        await self.db.flush()
        await self.db.refresh(dataset)
        logger.debug("dataset_record_created", dataset_id=dataset.id, name=dataset.name)
        return dataset

    async def get_latest_version(self, dataset_id: int) -> Optional[DatasetVersion]:
        """Get the latest version of a dataset."""
        result = await self.db.execute(
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset_id)
            .order_by(desc(DatasetVersion.version_number))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create_version(
        self,
        dataset_id: int,
        version_number: int,
        file_path: str,
        original_filename: str,
        file_size_bytes: int,
        file_format: str,
        checksum: str,
        created_by: int,
        row_count: Optional[int] = None,
        column_count: Optional[int] = None,
        parent_version_id: Optional[int] = None,
    ) -> DatasetVersion:
        """Create a new version entry for a dataset."""
        version = DatasetVersion(
            dataset_id=dataset_id,
            version_number=version_number,
            file_path=file_path,
            original_filename=original_filename,
            file_size_bytes=file_size_bytes,
            file_format=file_format,
            row_count=row_count,
            column_count=column_count,
            checksum=checksum,
            parent_version_id=parent_version_id,
            created_by=created_by,
        )
        self.db.add(version)
        await self.db.flush()
        await self.db.refresh(version)
        logger.debug("dataset_version_created", version_id=version.id, version_number=version.version_number)
        return version

    async def create_columns(
        self,
        version_id: int,
        columns_data: List[dict],
    ) -> List[DatasetColumn]:
        """Create column schema records for a version."""
        columns = []
        for col in columns_data:
            column = DatasetColumn(
                version_id=version_id,
                name=col["name"],
                position=col["position"],
                inferred_type=col["inferred_type"],
                null_count=col["null_count"],
                null_pct=col["null_pct"],
                unique_count=col["unique_count"],
                unique_pct=col["unique_pct"],
                stats=col["stats"],
            )
            self.db.add(column)
            columns.append(column)
        await self.db.flush()
        logger.debug("dataset_columns_created", count=len(columns), version_id=version_id)
        return columns

    async def get_version_by_id(self, version_id: int) -> Optional[DatasetVersion]:
        """Get dataset version by ID, loading columns."""
        result = await self.db.execute(
            select(DatasetVersion)
            .where(DatasetVersion.id == version_id)
            .options(selectinload(DatasetVersion.columns))
        )
        return result.scalar_one_or_none()


    async def get_dataset_versions(self, dataset_id: int) -> List[DatasetVersion]:
        """Get all versions of a dataset."""
        result = await self.db.execute(
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset_id)
            .order_by(desc(DatasetVersion.version_number))
        )
        return list(result.scalars().all())
