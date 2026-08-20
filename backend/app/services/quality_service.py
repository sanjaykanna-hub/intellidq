import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple
from app.models.database_models import DatasetVersion, DatasetColumn

class QualityService:
    @staticmethod
    def load_df(version: DatasetVersion) -> pd.DataFrame:
        if version.file_format == "csv":
            try:
                df = pd.read_csv(version.file_path, nrows=5)
                sep = ","
                if df.shape[1] <= 1:
                    df_semi = pd.read_csv(version.file_path, sep=";", nrows=5)
                    df_tab = pd.read_csv(version.file_path, sep="\t", nrows=5)
                    if df_semi.shape[1] > df.shape[1]:
                        sep = ";"
                    elif df_tab.shape[1] > df.shape[1]:
                        sep = "\t"
                return pd.read_csv(version.file_path, sep=sep)
            except Exception:
                return pd.read_csv(version.file_path)
        elif version.file_format == "xlsx":
            return pd.read_excel(version.file_path)
        else:
            raise ValueError(f"Unsupported file format: {version.file_format}")

    @classmethod
    def analyze_quality(cls, version: DatasetVersion, df: pd.DataFrame) -> Tuple[Dict[str, float], List[Dict[str, Any]], Dict[str, Any]]:
        total_rows = len(df)
        total_cols = len(df.columns)
        total_cells = total_rows * total_cols

        if total_cells == 0:
            return {}, [], {}

        # 1. Completeness
        total_missing = int(df.isna().sum().sum())
        completeness_score = 100.0 * (1.0 - (total_missing / total_cells))

        # 2. Uniqueness
        duplicate_rows = int(df.duplicated().sum())
        duplicate_pct = duplicate_rows / total_rows if total_rows > 0 else 0.0
        uniqueness_score = 100.0 * (1.0 - duplicate_pct)

        # 3. Validity & Consistency
        total_invalid = 0
        total_inconsistent = 0
        
        column_issues = []
        outliers_count_total = 0
        numerical_cells_total = 0

        # Load schemas from version.columns
        cols_by_name = {col.name: col for col in version.columns}

        for col_name in df.columns:
            series = df[col_name]
            col_db = cols_by_name.get(col_name)
            inferred_type = col_db.inferred_type if col_db else "text"
            
            # Drop nulls for validity checks
            non_null = series.dropna()
            
            # Check empty strings as invalid
            if inferred_type in ("text", "categorical"):
                empty_strings = int((non_null.astype(str).str.strip() == "").sum())
                total_invalid += empty_strings
                
                # Check case consistency in categorical
                if inferred_type == "categorical" and len(non_null) > 0:
                    unique_vals = non_null.astype(str).unique()
                    unique_lower = set(v.lower() for v in unique_vals)
                    if len(unique_vals) != len(unique_lower):
                        # Case inconsistency detected
                        # E.g. male, Male, MALE
                        val_counts = non_null.astype(str).value_counts()
                        lower_groups = {}
                        for val, count in val_counts.items():
                            val_lower = val.lower()
                            if val_lower not in lower_groups:
                                lower_groups[val_lower] = []
                            lower_groups[val_lower].append((val, count))
                        
                        col_inconsistent_cells = 0
                        for val_lower, group in lower_groups.items():
                            if len(group) > 1:
                                # Find the dominant variant (highest count)
                                group_sorted = sorted(group, key=lambda x: x[1], reverse=True)
                                dominant_val = group_sorted[0][0]
                                for val, count in group_sorted[1:]:
                                    col_inconsistent_cells += count
                        
                        total_inconsistent += col_inconsistent_cells
                        if col_inconsistent_cells > 0:
                            column_issues.append({
                                "column_name": col_name,
                                "issue_type": "consistency",
                                "severity": "MEDIUM" if (col_inconsistent_cells / total_rows) > 0.05 else "LOW",
                                "title": f"Inconsistent capitalization in {col_name}",
                                "description": f"Column '{col_name}' contains inconsistent values like "
                                              f"'{', '.join([g[0] for g in lower_groups[val_lower][:3]])}'.",
                                "evidence": {"variants": [g[0] for g in group]},
                                "affected_rows": col_inconsistent_cells,
                                "affected_pct": col_inconsistent_cells / total_rows
                            })

            elif inferred_type == "numerical":
                numerical_cells_total += len(non_null)
                # Check values that can't be converted to numeric
                invalid_numeric = 0
                for v in non_null:
                    try:
                        float(v)
                    except ValueError:
                        invalid_numeric += 1
                total_invalid += invalid_numeric
                
                if invalid_numeric > 0:
                    column_issues.append({
                        "column_name": col_name,
                        "issue_type": "validity",
                        "severity": "HIGH" if (invalid_numeric / total_rows) > 0.1 else "MEDIUM",
                        "title": f"Invalid numerical values in {col_name}",
                        "description": f"Column '{col_name}' is classified as numerical but contains {invalid_numeric} invalid non-numeric values.",
                        "evidence": {"invalid_count": invalid_numeric},
                        "affected_rows": invalid_numeric,
                        "affected_pct": invalid_numeric / total_rows
                    })

                # Check outliers using IQR
                if len(non_null) >= 4:
                    q1 = float(non_null.quantile(0.25))
                    q3 = float(non_null.quantile(0.75))
                    iqr = q3 - q1
                    lower_bound = q1 - 1.5 * iqr
                    upper_bound = q3 + 1.5 * iqr
                    outliers = non_null[(non_null < lower_bound) | (non_null > upper_bound)]
                    outliers_count = len(outliers)
                    outliers_count_total += outliers_count
                    
                    if outliers_count > 0:
                        column_issues.append({
                            "column_name": col_name,
                            "issue_type": "outliers",
                            "severity": "HIGH" if (outliers_count / len(non_null)) > 0.15 else "MEDIUM" if (outliers_count / len(non_null)) > 0.05 else "LOW",
                            "title": f"Outliers detected in {col_name}",
                            "description": f"Column '{col_name}' contains {outliers_count} outliers (IQR method). Bounds: [{lower_bound:.2f}, {upper_bound:.2f}].",
                            "evidence": {"outliers_count": outliers_count, "lower_bound": lower_bound, "upper_bound": upper_bound},
                            "affected_rows": outliers_count,
                            "affected_pct": outliers_count / len(non_null)
                        })

            elif inferred_type == "datetime":
                # Check invalid dates
                invalid_dates = 0
                for v in non_null:
                    try:
                        pd.to_datetime(v, errors="raise")
                    except Exception:
                        invalid_dates += 1
                total_invalid += invalid_dates
                if invalid_dates > 0:
                    column_issues.append({
                        "column_name": col_name,
                        "issue_type": "validity",
                        "severity": "HIGH" if (invalid_dates / total_rows) > 0.1 else "MEDIUM",
                        "title": f"Invalid datetime values in {col_name}",
                        "description": f"Column '{col_name}' is classified as datetime but contains {invalid_dates} values that cannot be parsed as dates.",
                        "evidence": {"invalid_count": invalid_dates},
                        "affected_rows": invalid_dates,
                        "affected_pct": invalid_dates / total_rows
                    })

        validity_score = 100.0 * (1.0 - (total_invalid / total_cells)) if total_cells > 0 else 100.0
        consistency_score = 100.0 * (1.0 - (total_inconsistent / total_rows)) if total_rows > 0 else 100.0
        distribution_health_score = 100.0 * (1.0 - (outliers_count_total / numerical_cells_total)) if numerical_cells_total > 0 else 100.0
        freshness_score = 100.0

        # 4. ML Readiness checks
        ml_readiness_checks = []
        ml_score_contrib = 100.0
        
        # Check constant columns
        constant_cols = []
        for col_name in df.columns:
            if df[col_name].nunique() == 1:
                constant_cols.append(col_name)
        if constant_cols:
            ml_score_contrib -= 20.0
            ml_readiness_checks.append({
                "passed": False,
                "title": "No constant features",
                "description": f"Columns contain constant values: {', '.join(constant_cols[:3])}."
            })
        else:
            ml_readiness_checks.append({
                "passed": True,
                "title": "No constant features",
                "description": "All columns contain variable data."
            })

        # Check duplicate rows
        if duplicate_pct > 0.05:
            ml_score_contrib -= 20.0
            ml_readiness_checks.append({
                "passed": False,
                "title": "Duplicate rate low",
                "description": f"High duplicate row rate of {duplicate_pct:.2%}. Might bias ML training."
            })
        else:
            ml_readiness_checks.append({
                "passed": True,
                "title": "Duplicate rate low",
                "description": f"Duplicate rate is low ({duplicate_pct:.2%})."
            })

        # Check missing values
        high_missing_cols = [col_name for col_name in df.columns if df[col_name].isna().mean() > 0.20]
        if high_missing_cols:
            ml_score_contrib -= 20.0
            ml_readiness_checks.append({
                "passed": False,
                "title": "Missing values acceptable",
                "description": f"Columns have > 20% missing values: {', '.join(high_missing_cols[:3])}."
            })
        else:
            ml_readiness_checks.append({
                "passed": True,
                "title": "Missing values acceptable",
                "description": "No columns exceed the 20% missing value threshold."
            })

        # Check outliers
        if outliers_count_total / total_rows > 0.10:
            ml_score_contrib -= 20.0
            ml_readiness_checks.append({
                "passed": False,
                "title": "Low outlier count",
                "description": f"High outlier rate of {(outliers_count_total / total_rows):.2%} detected."
            })
        else:
            ml_readiness_checks.append({
                "passed": True,
                "title": "Low outlier count",
                "description": "Outlier percentage is within acceptable limits."
            })

        # Check cardinality
        high_cardinality_cols = []
        for col_name in df.columns:
            col_db = cols_by_name.get(col_name)
            if col_db and col_db.inferred_type == "categorical":
                if col_db.unique_count > 100:
                    high_cardinality_cols.append(col_name)
        if high_cardinality_cols:
            ml_score_contrib -= 20.0
            ml_readiness_checks.append({
                "passed": False,
                "title": "Reasonable category cardinality",
                "description": f"Categorical columns with too many categories (>100): {', '.join(high_cardinality_cols[:3])}."
            })
        else:
            ml_readiness_checks.append({
                "passed": True,
                "title": "Reasonable category cardinality",
                "description": "All categorical columns have acceptable cardinality."
            })

        ml_readiness_score = max(0.0, ml_score_contrib)

        # 5. Composite score
        weights = {
            "completeness": 0.25,
            "validity": 0.20,
            "consistency": 0.15,
            "uniqueness": 0.15,
            "distribution_health": 0.15,
            "ml_readiness": 0.10,
            "freshness": 0.00
        }

        overall_score = (
            completeness_score * weights["completeness"] +
            validity_score * weights["validity"] +
            consistency_score * weights["consistency"] +
            uniqueness_score * weights["uniqueness"] +
            distribution_health_score * weights["distribution_health"] +
            ml_readiness_score * weights["ml_readiness"]
        )

        scores = {
            "overall_score": float(overall_score),
            "completeness_score": float(completeness_score),
            "validity_score": float(validity_score),
            "consistency_score": float(consistency_score),
            "uniqueness_score": float(uniqueness_score),
            "freshness_score": float(freshness_score),
            "distribution_health_score": float(distribution_health_score),
            "ml_readiness_score": float(ml_readiness_score)
        }

        # Format global issues
        issues = []
        if total_missing > 0:
            issues.append({
                "column_name": None,
                "issue_type": "completeness",
                "severity": "HIGH" if (total_missing / total_cells) > 0.2 else "MEDIUM" if (total_missing / total_cells) > 0.05 else "LOW",
                "title": "Missing cells detected",
                "description": f"Dataset contains {total_missing} missing cells ({total_missing/total_cells:.2%}).",
                "evidence": {"total_missing": total_missing, "missing_pct": total_missing/total_cells},
                "affected_rows": int(df.isna().any(axis=1).sum()),
                "affected_pct": float(df.isna().any(axis=1).sum() / total_rows)
            })

        if duplicate_rows > 0:
            issues.append({
                "column_name": None,
                "issue_type": "uniqueness",
                "severity": "HIGH" if duplicate_pct > 0.1 else "MEDIUM" if duplicate_pct > 0.02 else "LOW",
                "title": "Duplicate rows detected",
                "description": f"Dataset contains {duplicate_rows} duplicate rows ({duplicate_pct:.2%}).",
                "evidence": {"duplicate_count": duplicate_rows, "duplicate_pct": duplicate_pct},
                "affected_rows": duplicate_rows,
                "affected_pct": duplicate_pct
            })

        # Add column issues
        issues.extend(column_issues)

        # Build ML readiness meta
        ml_meta = {
            "checks": ml_readiness_checks
        }

        return scores, issues, ml_meta
