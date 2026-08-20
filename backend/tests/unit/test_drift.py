import pytest
import pandas as pd
import numpy as np
from app.models.database_models import DatasetVersion, DatasetColumn
from app.services.drift_service import DriftService

def test_drift_detection():
    # 1. Create schemas for reference and current versions
    ref_cols = [
        DatasetColumn(name="val1", inferred_type="numerical", null_pct=0.0, unique_count=100),
        DatasetColumn(name="category", inferred_type="categorical", null_pct=0.0, unique_count=2)
    ]
    ref_version = DatasetVersion(columns=ref_cols, file_format="csv", file_path="ref.csv")

    cur_cols = [
        DatasetColumn(name="val1", inferred_type="numerical", null_pct=0.0, unique_count=100),
        DatasetColumn(name="category", inferred_type="categorical", null_pct=0.0, unique_count=2)
    ]
    cur_version = DatasetVersion(columns=cur_cols, file_format="csv", file_path="cur.csv")

    # 2. Generate shifted datasets
    np.random.seed(42)
    ref_df = pd.DataFrame({
        "val1": np.random.normal(loc=0.0, scale=1.0, size=100),
        "category": ["A"] * 50 + ["B"] * 50
    })

    # Shift val1 mean and category proportions in current version
    cur_df = pd.DataFrame({
        "val1": np.random.normal(loc=2.0, scale=1.0, size=100), # shifted mean
        "category": ["A"] * 80 + ["B"] * 20 # shifted proportion
    })

    # 3. Run drift detection
    drift_results = DriftService.analyze_drift(ref_version, cur_version, ref_df, cur_df)

    # 4. Verify results
    assert len(drift_results) >= 2
    
    val1_drift = next(d for d in drift_results if d["column_name"] == "val1")
    assert val1_drift["drift_detected"] is True
    assert val1_drift["drift_type"] == "numerical"
    assert val1_drift["severity"] in ("MEDIUM", "HIGH")

    cat_drift = next(d for d in drift_results if d["column_name"] == "category")
    assert cat_drift["drift_detected"] is True
    assert cat_drift["drift_type"] == "categorical"
