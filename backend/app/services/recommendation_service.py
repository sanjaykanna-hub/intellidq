from typing import List, Dict, Any

class RecommendationService:
    @classmethod
    def generate_recommendations(
        cls,
        quality_result_id: int,
        issues: List[Dict[str, Any]],
        anomaly_res: Dict[str, Any],
        drift_res: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Generate rule-based recommendations based on issues, anomalies, and drift.
        Returns a list of dicts matching the Recommendation model columns.
        """
        recommendations = []
        priority_counter = 1

        # 1. Missing Values Recommendation
        missing_issues = [i for i in issues if i["issue_type"] == "completeness"]
        if missing_issues:
            # Aggregate stats
            high_severity = any(i["severity"] == "HIGH" for i in missing_issues)
            affected_cols = [i["column_name"] for i in missing_issues if i["column_name"]]
            
            description = (
                "Dataset contains missing values. "
                + (f"Affected columns: {', '.join(affected_cols[:3])}." if affected_cols else "")
            )
            
            recommendations.append({
                "quality_result_id": quality_result_id,
                "issue_type": "completeness",
                "severity": "HIGH" if high_severity else "MEDIUM",
                "title": "Investigate and resolve missing values",
                "description": description,
                "action": "Investigate data sources and consider median/mean imputation depending on distribution skew.",
                "reason": "Missing values reduce the reliability of downstream analysis and can cause training errors in machine-learning models.",
                "evidence": {"affected_columns": affected_cols},
                "priority": priority_counter
            })
            priority_counter += 1

        # 2. Duplicate Rows Recommendation
        dup_issues = [i for i in issues if i["issue_type"] == "uniqueness"]
        if dup_issues:
            first_dup = dup_issues[0]
            recommendations.append({
                "quality_result_id": quality_result_id,
                "issue_type": "uniqueness",
                "severity": first_dup["severity"],
                "title": "De-duplicate records and check ingest pipeline",
                "description": f"Dataset contains duplicate rows ({first_dup['affected_pct']:.2%} of rows are duplicate).",
                "action": "Investigate the duplicate-generation process upstream before deduplicating rows.",
                "reason": "Duplicate records inflate statistical counts, distort statistical summaries, and lead to overfitting in machine-learning models.",
                "evidence": first_dup["evidence"],
                "priority": priority_counter
            })
            priority_counter += 1

        # 3. Capitalization Inconsistencies Recommendation
        consistency_issues = [i for i in issues if i["issue_type"] == "consistency"]
        if consistency_issues:
            affected_cols = [i["column_name"] for i in consistency_issues if i["column_name"]]
            recommendations.append({
                "quality_result_id": quality_result_id,
                "issue_type": "consistency",
                "severity": "LOW",
                "title": "Standardize categorical text values",
                "description": f"Capitalization or format differences detected in: {', '.join(affected_cols[:3])}.",
                "action": "Apply standard text normalization (e.g. converting to lowercase or stripping whitespace) on key categoricals.",
                "reason": "String format inconsistencies split unique categorical levels (e.g., 'Male' and 'male' are parsed as separate classes), leading to inaccurate grouping and sub-optimal modeling.",
                "evidence": {"affected_columns": affected_cols},
                "priority": priority_counter
            })
            priority_counter += 1

        # 4. Outliers Recommendation
        outlier_issues = [i for i in issues if i["issue_type"] == "outliers"]
        if outlier_issues:
            affected_cols = [i["column_name"] for i in outlier_issues if i["column_name"]]
            recommendations.append({
                "quality_result_id": quality_result_id,
                "issue_type": "outliers",
                "severity": "MEDIUM",
                "title": "Review extreme numerical outliers",
                "description": f"Extreme outliers detected in columns: {', '.join(affected_cols[:3])}.",
                "action": "Verify if outliers represent real observations or recording errors. Consider robust scaling or clipping values for ML models.",
                "reason": "Extreme values heavily skew linear calculations, inflate standard deviation, and disrupt model training convergence.",
                "evidence": {"affected_columns": affected_cols},
                "priority": priority_counter
            })
            priority_counter += 1

        # 5. High Anomaly Rate Recommendation
        anomaly_count = anomaly_res.get("anomaly_count", 0)
        anomaly_pct = anomaly_res.get("anomaly_pct", 0.0)
        if anomaly_count > 0:
            recommendations.append({
                "quality_result_id": quality_result_id,
                "issue_type": "anomalies",
                "severity": "HIGH" if anomaly_pct > 0.1 else "MEDIUM",
                "title": "Inspect multivariate anomalies",
                "description": f"Detected {anomaly_count} anomalous records ({anomaly_pct:.2%} of total dataset).",
                "action": "Filter and inspect the anomalous records to identify if they correspond to data corruption or unique physical events.",
                "reason": "Multivariate anomalies are unexpected observations when combining multiple features. An anomaly is an unusual observation and is not necessarily an incorrect record.",
                "evidence": {"anomaly_count": anomaly_count, "anomaly_pct": anomaly_pct},
                "priority": priority_counter
            })
            priority_counter += 1

        # 6. Data Drift Recommendation
        drifted_cols = [d for d in drift_res if d.get("drift_detected")]
        if drifted_cols:
            drift_names = [d["column_name"] for d in drifted_cols if d.get("column_name")]
            recommendations.append({
                "quality_result_id": quality_result_id,
                "issue_type": "drift",
                "severity": "HIGH" if any(d["severity"] == "HIGH" for d in drifted_cols) else "MEDIUM",
                "title": "Re-calibrate models due to data drift",
                "description": f"Data distribution changes detected in: {', '.join(drift_names[:3])}.",
                "action": "Compare current data source and reference distribution before using the dataset for model inference or retraining.",
                "reason": "When feature distributions drift significantly compared to training history, machine-learning models suffer from silent performance degradation.",
                "evidence": {"drifted_columns": drift_names},
                "priority": priority_counter
            })
            priority_counter += 1

        return recommendations
