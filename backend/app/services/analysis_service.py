from datetime import datetime, timezone
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional

from app.core.exceptions import NotFoundException, ForbiddenException, ValidationException
from app.models.database_models import (
    User, Dataset, DatasetVersion, AnalysisJob,
    QualityResult, QualityIssue, AnomalyResult, DriftResult, Recommendation
)
from app.repositories.dataset_repository import DatasetRepository
from app.services.quality_service import QualityService
from app.services.anomaly_service import AnomalyService
from app.services.drift_service import DriftService
from app.services.recommendation_service import RecommendationService

logger = structlog.get_logger(__name__)

class AnalysisService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = DatasetRepository(db)

    async def run_analysis(
        self,
        user: User,
        dataset_id: int,
        version_id: int,
        detect_anomalies: bool = True,
        detect_drift: bool = True,
        reference_version_id: Optional[int] = None,
        missing_threshold: float = 0.20
    ) -> AnalysisJob:
        """
        Orchestrate and run dataset profiling, quality, anomaly, drift, and recommendation calculations synchronously.
        Saves all results to the database.
        """
        # 1. Fetch and validate dataset version
        dataset = await self.repo.get_by_id(dataset_id)
        if not dataset:
            raise NotFoundException(f"Dataset with ID {dataset_id} not found.")
        if dataset.user_id != user.id:
            raise ForbiddenException("Access to this dataset is forbidden.")

        version = await self.repo.get_version_by_id(version_id)
        if not version or version.dataset_id != dataset_id:
            raise NotFoundException(f"Dataset version {version_id} not found for this dataset.")

        # 2. Create AnalysisJob entry
        job = AnalysisJob(
            dataset_version_id=version.id,
            job_type="full",
            status="running",
            parameters={
                "detect_anomalies": detect_anomalies,
                "detect_drift": detect_drift,
                "reference_version_id": reference_version_id,
                "missing_threshold": missing_threshold
            },
            started_at=datetime.now(timezone.utc),
            created_by=user.id
        )
        self.db.add(job)
        await self.db.flush()

        try:
            # 3. Load dataframe
            df = QualityService.load_df(version)

            # 4. Run Quality Engine
            scores, issues, ml_meta = QualityService.analyze_quality(version, df)

            # 5. Create QualityResult
            q_res = QualityResult(
                analysis_job_id=job.id,
                dataset_version_id=version.id,
                overall_score=scores["overall_score"],
                completeness_score=scores["completeness_score"],
                validity_score=scores["validity_score"],
                consistency_score=scores["consistency_score"],
                uniqueness_score=scores["uniqueness_score"],
                freshness_score=scores["freshness_score"],
                distribution_health_score=scores["distribution_health_score"],
                ml_readiness_score=scores["ml_readiness_score"],
                weights={
                    "completeness": 0.25,
                    "validity": 0.20,
                    "consistency": 0.15,
                    "uniqueness": 0.15,
                    "distribution_health": 0.15,
                    "ml_readiness": 0.10,
                    "freshness": 0.00
                }
            )
            self.db.add(q_res)
            await self.db.flush()

            # Save QualityIssues and auto-create Incidents for HIGH / CRITICAL severities
            from app.models.database_models import Incident
            for issue in issues:
                q_issue = QualityIssue(
                    quality_result_id=q_res.id,
                    column_name=issue["column_name"],
                    issue_type=issue["issue_type"],
                    severity=issue["severity"],
                    title=issue["title"],
                    description=issue["description"],
                    evidence=issue["evidence"],
                    affected_rows=issue.get("affected_rows"),
                    affected_pct=issue.get("affected_pct")
                )
                self.db.add(q_issue)

                # Check for critical/high severity to spawn an incident
                if issue["severity"] in ("HIGH", "CRITICAL"):
                    col_str = f" in column '{issue['column_name']}'" if issue['column_name'] else ""
                    incident = Incident(
                        dataset_id=dataset_id,
                        dataset_version_id=version_id,
                        incident_type=issue["issue_type"],
                        severity=issue["severity"],
                        status="open",
                        title=f"{issue['title']}{col_str}",
                        description=issue["description"],
                        evidence=issue["evidence"],
                        impact="Potential impact on downstream ML models trained on this feature."
                    )
                    self.db.add(incident)


            # 6. Anomaly Detection
            anomaly_data = {
                "anomaly_count": 0,
                "anomaly_pct": 0.0,
                "anomaly_indices": [],
                "scores": {},
                "features_used": []
            }
            if detect_anomalies:
                anomaly_data = AnomalyService.detect_anomalies(version, df)
                a_res = AnomalyResult(
                    analysis_job_id=job.id,
                    dataset_version_id=version.id,
                    algorithm=anomaly_data["algorithm"],
                    algorithm_parameters=anomaly_data["algorithm_parameters"],
                    anomaly_count=anomaly_data["anomaly_count"],
                    anomaly_pct=anomaly_data["anomaly_pct"],
                    anomaly_indices=anomaly_data["anomaly_indices"],
                    scores=anomaly_data["scores"],
                    features_used=anomaly_data["features_used"]
                )
                self.db.add(a_res)

            # 7. Drift Detection
            drift_data = []
            if detect_drift and reference_version_id:
                ref_version = await self.repo.get_version_by_id(reference_version_id)
                if ref_version and ref_version.dataset_id == dataset_id:
                    ref_df = QualityService.load_df(ref_version)
                    drift_data = DriftService.analyze_drift(ref_version, version, ref_df, df)
                    for drift_item in drift_data:
                        d_res = DriftResult(
                            analysis_job_id=job.id,
                            reference_version_id=ref_version.id,
                            current_version_id=version.id,
                            column_name=drift_item["column_name"],
                            drift_type=drift_item["drift_type"],
                            test_used=drift_item["test_used"],
                            statistic=drift_item.get("statistic"),
                            p_value=drift_item.get("p_value"),
                            drift_magnitude=drift_item.get("drift_magnitude"),
                            drift_detected=drift_item["drift_detected"],
                            severity=drift_item["severity"],
                            evidence=drift_item["evidence"]
                        )
                        self.db.add(d_res)

            # 8. Recommendation Engine
            recs = RecommendationService.generate_recommendations(q_res.id, issues, anomaly_data, drift_data)
            for rec in recs:
                db_rec = Recommendation(
                    quality_result_id=q_res.id,
                    issue_type=rec["issue_type"],
                    severity=rec["severity"],
                    title=rec["title"],
                    description=rec["description"],
                    action=rec["action"],
                    reason=rec["reason"],
                    evidence=rec["evidence"],
                    priority=rec["priority"]
                )
                self.db.add(db_rec)

            # 9. Update Dataset status and summary quality score
            # We can expose overall_score on Dataset model or latest_version.
            # (Wait, let's keep the core db tables intact and write values to them)
            
            # Commit job state
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            
            logger.info("dataset_analysis_completed", dataset_id=dataset_id, version_id=version_id, overall_score=scores["overall_score"])

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            job.completed_at = datetime.now(timezone.utc)
            logger.error("dataset_analysis_failed", dataset_id=dataset_id, version_id=version_id, error=str(e))
            raise

        await self.db.flush()
        await self.db.refresh(job)
        return job
