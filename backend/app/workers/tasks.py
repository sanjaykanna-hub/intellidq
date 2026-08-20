"""
IntelliDQ — Celery Background Task Workers

Phase 19 implementation: expensive operations (dataset analysis,
anomaly detection, drift detection, ML experiments, repair execution)
are moved to Celery tasks to avoid blocking HTTP requests.

Current status (Phase 1): This module defines the Celery app instance
and placeholder task structure. Tasks are not yet wired to the analysis
pipeline. The worker service in Docker Compose starts cleanly but has
no tasks to process until Phase 19.
"""
from celery import Celery
from app.core.config import settings

# Create Celery application instance
celery_app = Celery(
    "intellidq",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Retry configuration
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_max_retries=3,
    task_default_retry_delay=60,  # seconds
    # Result expiry
    result_expires=86400,  # 24 hours
)


# ─────────────────────────────────────────────────────────
# PHASE 19 TASKS (stubs — will be implemented in Phase 19)
# ─────────────────────────────────────────────────────────

@celery_app.task(name="tasks.analyze_dataset", bind=True)
def analyze_dataset_task(self, analysis_job_id: int) -> dict:
    """
    Background task: run full dataset analysis pipeline.

    Steps:
    1. Load dataset from storage
    2. Run profiler
    3. Run quality engine
    4. Run anomaly detector
    5. Run drift detector (if reference version specified)
    6. Generate recommendations
    7. Update analysis job status to COMPLETED

    NOTE: Not yet implemented. Will be wired in Phase 19.
    """
    raise NotImplementedError(
        "analyze_dataset_task is not yet implemented. "
        "This task will be activated in Phase 19 (Celery + Redis)."
    )


@celery_app.task(name="tasks.run_ml_experiment", bind=True)
def run_ml_experiment_task(self, experiment_id: int) -> dict:
    """
    Background task: train model and evaluate ML impact.

    NOTE: Not yet implemented. Will be wired in Phase 19.
    """
    raise NotImplementedError(
        "run_ml_experiment_task is not yet implemented. "
        "This task will be activated in Phase 19 (Celery + Redis)."
    )


@celery_app.task(name="tasks.execute_repair", bind=True)
def execute_repair_task(self, repair_job_id: int) -> dict:
    """
    Background task: execute approved repair operations.

    NOTE: Not yet implemented. Will be wired in Phase 19.
    """
    raise NotImplementedError(
        "execute_repair_task is not yet implemented. "
        "This task will be activated in Phase 19 (Celery + Redis)."
    )
