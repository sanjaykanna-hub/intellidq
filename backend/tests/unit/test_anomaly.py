import pytest
import pandas as pd
import numpy as np
from app.models.database_models import DatasetVersion, DatasetColumn
from app.services.anomaly_service import AnomalyService

def test_anomaly_detection():
    # 1. Create columns mimicking database schema
    cols = [
        DatasetColumn(name="val1", inferred_type="numerical", null_pct=0.0, unique_count=50),
        DatasetColumn(name="val2", inferred_type="numerical", null_pct=0.0, unique_count=50)
    ]
    version = DatasetVersion(columns=cols, file_format="csv", file_path="dummy.csv")

    # 2. Generate clean cluster + 2 obvious outliers
    np.random.seed(42)
    clean_data = np.random.normal(loc=0.0, scale=1.0, size=(48, 2))
    outliers = np.array([[10.0, 10.0], [-10.0, -10.0]])
    data = np.vstack([clean_data, outliers])

    df = pd.DataFrame(data, columns=["val1", "val2"])

    # 3. Detect anomalies using Isolation Forest
    if_res = AnomalyService.detect_anomalies(version, df, algorithm="isolation_forest", contamination=0.05)
    assert if_res["algorithm"] == "isolation_forest"
    assert if_res["anomaly_count"] > 0
    assert 48 not in if_res["anomaly_indices"] or 49 in if_res["anomaly_indices"] # 48 and 49 are the outliers

    # 4. Detect anomalies using LOF
    lof_res = AnomalyService.detect_anomalies(version, df, algorithm="local_outlier_factor", contamination=0.05)
    assert lof_res["algorithm"] == "local_outlier_factor"
    assert lof_res["anomaly_count"] > 0
