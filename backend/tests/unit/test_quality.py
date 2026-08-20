import pytest
import pandas as pd
from app.models.database_models import DatasetVersion, DatasetColumn
from app.services.quality_service import QualityService

def test_analyze_quality_basic():
    # 1. Create dummy dataset columns mimicking database objects
    cols = [
        DatasetColumn(name="id", inferred_type="numerical", null_pct=0.0, unique_count=5),
        DatasetColumn(name="name", inferred_type="text", null_pct=0.0, unique_count=5),
        DatasetColumn(name="age", inferred_type="numerical", null_pct=0.2, unique_count=4),
        DatasetColumn(name="gender", inferred_type="categorical", null_pct=0.0, unique_count=3)
    ]
    version = DatasetVersion(columns=cols, file_format="csv", file_path="dummy.csv")

    # 2. Create dummy dataframe
    df = pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "name": ["Alice", "Bob", "Charlie", "David", "Eve"],
        "age": [25.0, 30.0, None, 22.0, 45.0],
        "gender": ["Male", "female", "MALE", "Female", "Female"]
    })

    # 3. Analyze quality
    scores, issues, ml_meta = QualityService.analyze_quality(version, df)

    # 4. Verify scores
    assert "overall_score" in scores
    assert scores["completeness_score"] == 95.0
    assert scores["uniqueness_score"] == 100.0
    assert "consistency_score" in scores
    
    # Check that issues were found
    issue_types = [issue["issue_type"] for issue in issues]
    assert "completeness" in issue_types
    assert "consistency" in issue_types
