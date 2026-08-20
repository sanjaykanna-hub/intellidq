import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from typing import List, Dict, Any
from app.models.database_models import DatasetVersion

class DriftService:
    @classmethod
    def analyze_drift(
        cls,
        ref_version: DatasetVersion,
        cur_version: DatasetVersion,
        ref_df: pd.DataFrame,
        cur_df: pd.DataFrame
    ) -> List[Dict[str, Any]]:
        """
        Compare ref_df vs cur_df to detect drift in numerical and categorical features.
        Returns a list of dicts that can be mapped to DriftResult model fields.
        """
        drift_results = []

        ref_cols = {col.name: col for col in ref_version.columns}
        cur_cols = {col.name: col for col in cur_version.columns}

        # ── Schema Changes (Added/Removed/DataType Changed) ───────────
        # Column Removals (Critical)
        removed_cols = set(ref_cols.keys()) - set(cur_cols.keys())
        for col_name in removed_cols:
            drift_results.append({
                "column_name": col_name,
                "drift_type": "schema",
                "test_used": "Column Removed",
                "statistic": 1.0,
                "p_value": None,
                "drift_magnitude": 1.0,
                "drift_detected": True,
                "severity": "CRITICAL",
                "evidence": {
                    "expected_type": ref_cols[col_name].inferred_type,
                    "status": "removed"
                }
            })

        # Column Additions (Low severity, informational)
        added_cols = set(cur_cols.keys()) - set(ref_cols.keys())
        for col_name in added_cols:
            drift_results.append({
                "column_name": col_name,
                "drift_type": "schema",
                "test_used": "Column Added",
                "statistic": 1.0,
                "p_value": None,
                "drift_magnitude": 1.0,
                "drift_detected": True,
                "severity": "LOW",
                "evidence": {
                    "current_type": cur_cols[col_name].inferred_type,
                    "status": "added"
                }
            })

        # DataType Changes (Critical)
        common_col_names = set(ref_cols.keys()).intersection(set(cur_cols.keys()))
        for col_name in list(common_col_names):
            ref_col = ref_cols[col_name]
            cur_col = cur_cols[col_name]
            if ref_col.inferred_type != cur_col.inferred_type:
                drift_results.append({
                    "column_name": col_name,
                    "drift_type": "schema",
                    "test_used": "DataType Change",
                    "statistic": 1.0,
                    "p_value": None,
                    "drift_magnitude": 1.0,
                    "drift_detected": True,
                    "severity": "CRITICAL",
                    "evidence": {
                        "expected_type": ref_col.inferred_type,
                        "current_type": cur_col.inferred_type,
                        "status": "type_changed"
                    }
                })
                # Remove from common_col_names to avoid running value drift tests on incompatible types
                common_col_names.remove(col_name)


        for col_name in common_col_names:
            ref_col = ref_cols[col_name]
            cur_col = cur_cols[col_name]

            ref_series = ref_df[col_name].dropna()
            cur_series = cur_df[col_name].dropna()

            if len(ref_series) == 0 or len(cur_series) == 0:
                continue

            # 1. Distribution Drift
            if ref_col.inferred_type == "numerical" and cur_col.inferred_type == "numerical":
                try:
                    res = ks_2samp(ref_series, cur_series)
                    statistic = float(res.statistic)
                    p_value = float(res.pvalue)
                    
                    # If p-value is extremely small, reject null hypothesis (distributions are identical)
                    drift_detected = p_value < 0.05
                    drift_magnitude = statistic
                    
                    severity = "NONE"
                    if drift_detected:
                        severity = "HIGH" if drift_magnitude > 0.25 else "MEDIUM" if drift_magnitude > 0.10 else "LOW"

                    drift_results.append({
                        "column_name": col_name,
                        "drift_type": "numerical",
                        "test_used": "KS Test",
                        "statistic": statistic,
                        "p_value": p_value,
                        "drift_magnitude": drift_magnitude,
                        "drift_detected": drift_detected,
                        "severity": severity,
                        "evidence": {
                            "ref_mean": float(ref_series.mean()),
                            "cur_mean": float(cur_series.mean()),
                            "ref_std": float(ref_series.std()) if len(ref_series) > 1 else 0.0,
                            "cur_std": float(cur_series.std()) if len(cur_series) > 1 else 0.0
                        }
                    })
                except Exception:
                    pass

            elif ref_col.inferred_type in ("categorical", "boolean") and cur_col.inferred_type in ("categorical", "boolean"):
                try:
                    # Calculate proportions
                    ref_props = ref_series.astype(str).value_counts(normalize=True)
                    cur_props = cur_series.astype(str).value_counts(normalize=True)

                    all_keys = set(ref_props.index).union(set(cur_props.index))
                    max_diff = 0.0
                    ref_dist = {}
                    cur_dist = {}

                    for key in all_keys:
                        r_p = float(ref_props.get(key, 0.0))
                        c_p = float(cur_props.get(key, 0.0))
                        ref_dist[key] = r_p
                        cur_dist[key] = c_p
                        max_diff = max(max_diff, abs(r_p - c_p))

                    # Flag drift if any category shifts by > 10%
                    drift_detected = max_diff > 0.10
                    severity = "NONE"
                    if drift_detected:
                        severity = "HIGH" if max_diff > 0.25 else "MEDIUM" if max_diff > 0.10 else "LOW"

                    drift_results.append({
                        "column_name": col_name,
                        "drift_type": "categorical",
                        "test_used": "Proportion Shift Test",
                        "statistic": max_diff,
                        "p_value": None,
                        "drift_magnitude": max_diff,
                        "drift_detected": drift_detected,
                        "severity": severity,
                        "evidence": {
                            "ref_distribution": ref_dist,
                            "cur_distribution": cur_dist
                        }
                    })
                except Exception:
                    pass

            # 2. Missing Value Percentage Drift
            ref_null_pct = ref_col.null_pct
            cur_null_pct = cur_col.null_pct
            null_diff = abs(ref_null_pct - cur_null_pct)
            
            if null_diff > 0.10: # > 10% change in null percentage
                drift_results.append({
                    "column_name": col_name,
                    "drift_type": "missing_value",
                    "test_used": "Missing Rate Shift",
                    "statistic": null_diff,
                    "p_value": None,
                    "drift_magnitude": null_diff,
                    "drift_detected": True,
                    "severity": "HIGH" if null_diff > 0.25 else "MEDIUM",
                    "evidence": {
                        "ref_null_pct": ref_null_pct,
                        "cur_null_pct": cur_null_pct
                    }
                })

        return drift_results
