from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import List, Optional, Any, Dict

# ── Column schemas ────────────────────────────────────────────────────

class DatasetColumnResponse(BaseModel):
    id: int
    version_id: int
    name: str
    position: int
    inferred_type: str
    null_count: int
    null_pct: float
    unique_count: int
    unique_pct: float
    stats: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ── Version schemas ───────────────────────────────────────────────────

class DatasetVersionResponse(BaseModel):
    id: int
    dataset_id: int
    version_number: int
    original_filename: str
    file_size_bytes: int
    file_format: str
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    checksum: str
    parent_version_id: Optional[int] = None
    created_at: datetime
    created_by: int

    model_config = ConfigDict(from_attributes=True)


class DatasetVersionDetailResponse(DatasetVersionResponse):
    columns: List[DatasetColumnResponse] = []
    correlation_matrix: Optional[Dict[str, Dict[str, float]]] = None
    missing_values_by_column: Optional[Dict[str, int]] = None



# ── Dataset schemas ───────────────────────────────────────────────────

class DatasetCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)


class DatasetResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime
    latest_version: Optional[DatasetVersionResponse] = None

    model_config = ConfigDict(from_attributes=True)


class DatasetDetailResponse(DatasetResponse):
    versions: List[DatasetVersionResponse] = []

class DatasetRenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)

