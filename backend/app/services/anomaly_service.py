import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from app.models.database_models import DatasetVersion

class AnomalyService:
    @classmethod
    def detect_anomalies(
        cls,
        version: DatasetVersion,
        df: pd.DataFrame,
        algorithm: str = "isolation_forest",
        contamination: float = 0.05
    ) -> Dict[str, Any]:
        """
        Run anomaly detection using Isolation Forest or LOF on numerical columns.
        Returns: {
            "algorithm": str,
            "algorithm_parameters": dict,
            "anomaly_count": int,
            "anomaly_pct": float,
            "anomaly_indices": list of ints,
            "scores": dict of {idx: score},
            "features_used": list of strs
        }
        """
        # Find numerical columns
        numerical_cols = []
        for col in version.columns:
            if col.inferred_type == "numerical":
                numerical_cols.append(col.name)
        
        if not numerical_cols:
            return {
                "algorithm": algorithm,
                "algorithm_parameters": {"contamination": contamination},
                "anomaly_count": 0,
                "anomaly_pct": 0.0,
                "anomaly_indices": [],
                "scores": {},
                "features_used": []
            }

        # Select columns and handle missing values by median imputation
        X = df[numerical_cols].copy()
        for col in numerical_cols:
            median_val = X[col].median()
            if pd.isna(median_val):
                median_val = 0.0
            X[col] = X[col].fillna(median_val)

        # Scale data
        try:
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
        except Exception:
            # If scaling fails (e.g. constant columns)
            X_scaled = X.to_numpy()

        anomaly_indices = []
        scores = {}
        
        # Ensure we have rows to analyze
        if len(df) > 0:
            if algorithm == "local_outlier_factor":
                # For LOF, if we have very few rows, adjust n_neighbors
                n_neighbors = min(20, len(df) - 1)
                n_neighbors = max(2, n_neighbors)
                clf = LocalOutlierFactor(n_neighbors=n_neighbors, contamination=contamination)
                # LOF: -1 for anomalies, 1 for normal
                preds = clf.fit_predict(X_scaled)
                raw_scores = clf.negative_outlier_factor_
            else:
                # Default to isolation_forest
                clf = IsolationForest(contamination=contamination, random_state=42)
                preds = clf.fit(X_scaled).predict(X_scaled)
                raw_scores = clf.score_samples(X_scaled)

            # Map predictions to index
            for idx, pred in enumerate(preds):
                if pred == -1:
                    anomaly_indices.append(idx)
                scores[str(idx)] = float(raw_scores[idx])

        anomaly_count = len(anomaly_indices)
        anomaly_pct = anomaly_count / len(df) if len(df) > 0 else 0.0

        return {
            "algorithm": algorithm,
            "algorithm_parameters": {
                "contamination": contamination,
                "random_state": 42 if algorithm == "isolation_forest" else None
            },
            "anomaly_count": anomaly_count,
            "anomaly_pct": anomaly_pct,
            "anomaly_indices": anomaly_indices,
            "scores": scores,
            "features_used": numerical_cols
        }
