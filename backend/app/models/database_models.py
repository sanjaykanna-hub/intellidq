from datetime import datetime
from typing import Optional, List
from sqlalchemy import JSON, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database.connection import Base

class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    password_hash: Mapped[str]
    full_name: Mapped[str]
    role: Mapped[str] = mapped_column(default='analyst')
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

class Dataset(Base):
    __tablename__ = 'datasets'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    name: Mapped[str] = mapped_column(index=True)
    description: Mapped[Optional[str]]
    status: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    # Relationships
    versions: Mapped[List["DatasetVersion"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")

class DatasetVersion(Base):
    __tablename__ = 'dataset_versions'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey('datasets.id'))
    version_number: Mapped[int]
    file_path: Mapped[str]
    original_filename: Mapped[str]
    file_size_bytes: Mapped[int]
    file_format: Mapped[str]
    row_count: Mapped[Optional[int]]
    column_count: Mapped[Optional[int]]
    checksum: Mapped[str]
    parent_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey('dataset_versions.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))

    # Relationships
    dataset: Mapped["Dataset"] = relationship(back_populates="versions")
    columns: Mapped[List["DatasetColumn"]] = relationship(back_populates="version", cascade="all, delete-orphan")

class DatasetColumn(Base):
    __tablename__ = 'dataset_columns'

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    name: Mapped[str]
    position: Mapped[int]
    inferred_type: Mapped[str]
    null_count: Mapped[int]
    null_pct: Mapped[float]
    unique_count: Mapped[int]
    unique_pct: Mapped[float]
    stats: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    # Relationships
    version: Mapped["DatasetVersion"] = relationship(back_populates="columns")


class AnalysisJob(Base):
    __tablename__ = 'analysis_jobs'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    job_type: Mapped[str]
    status: Mapped[str]
    parameters: Mapped[Optional[dict]] = mapped_column(JSON)
    error_message: Mapped[Optional[str]]
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))

class QualityResult(Base):
    __tablename__ = 'quality_results'

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_job_id: Mapped[int] = mapped_column(ForeignKey('analysis_jobs.id'), unique=True)
    dataset_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'), index=True)
    overall_score: Mapped[float]
    completeness_score: Mapped[float]
    validity_score: Mapped[float]
    consistency_score: Mapped[float]
    uniqueness_score: Mapped[float]
    freshness_score: Mapped[float]
    distribution_health_score: Mapped[float]
    ml_readiness_score: Mapped[float]
    weights: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

class QualityIssue(Base):
    __tablename__ = 'quality_issues'

    id: Mapped[int] = mapped_column(primary_key=True)
    quality_result_id: Mapped[int] = mapped_column(ForeignKey('quality_results.id'))
    column_name: Mapped[Optional[str]]
    issue_type: Mapped[str]
    severity: Mapped[str]
    title: Mapped[str]
    description: Mapped[str]
    evidence: Mapped[dict] = mapped_column(JSON)
    affected_rows: Mapped[Optional[int]]
    affected_pct: Mapped[Optional[float]]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

class AnomalyResult(Base):
    __tablename__ = 'anomaly_results'

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_job_id: Mapped[int] = mapped_column(ForeignKey('analysis_jobs.id'))
    dataset_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    algorithm: Mapped[str]
    algorithm_parameters: Mapped[dict] = mapped_column(JSON)
    anomaly_count: Mapped[int]
    anomaly_pct: Mapped[float]
    anomaly_indices: Mapped[list] = mapped_column(JSON)
    scores: Mapped[dict] = mapped_column(JSON)
    features_used: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

class DriftResult(Base):
    __tablename__ = 'drift_results'

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_job_id: Mapped[int] = mapped_column(ForeignKey('analysis_jobs.id'))
    reference_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    current_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    column_name: Mapped[Optional[str]]
    drift_type: Mapped[str]
    test_used: Mapped[str]
    statistic: Mapped[Optional[float]]
    p_value: Mapped[Optional[float]]
    drift_magnitude: Mapped[Optional[float]]
    drift_detected: Mapped[bool]
    severity: Mapped[str]
    evidence: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

class Recommendation(Base):
    __tablename__ = 'recommendations'

    id: Mapped[int] = mapped_column(primary_key=True)
    quality_result_id: Mapped[int] = mapped_column(ForeignKey('quality_results.id'))
    issue_type: Mapped[str]
    severity: Mapped[str]
    title: Mapped[str]
    description: Mapped[str]
    action: Mapped[str]
    reason: Mapped[str]
    evidence: Mapped[dict] = mapped_column(JSON)
    priority: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

class RepairJob(Base):
    __tablename__ = 'repair_jobs'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    proposed_actions: Mapped[list] = mapped_column(JSON)
    status: Mapped[str]
    approved_by: Mapped[Optional[int]] = mapped_column(ForeignKey('users.id'))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    result_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey('dataset_versions.id'))
    error_message: Mapped[Optional[str]]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))

class LineageEvent(Base):
    __tablename__ = 'lineage_events'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey('datasets.id'))
    dataset_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey('dataset_versions.id'))
    event_type: Mapped[str]
    title: Mapped[str]
    description: Mapped[str]
    event_metadata: Mapped[dict] = mapped_column(JSON)  # renamed from 'metadata' (SQLAlchemy reserved)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())


class Incident(Base):
    __tablename__ = 'incidents'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey('datasets.id'))
    dataset_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey('dataset_versions.id'))
    incident_type: Mapped[str]
    severity: Mapped[str]
    status: Mapped[str]
    title: Mapped[str]
    description: Mapped[str]
    evidence: Mapped[dict] = mapped_column(JSON)
    impact: Mapped[Optional[str]]
    resolution: Mapped[Optional[str]]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    assigned_to: Mapped[Optional[int]] = mapped_column(ForeignKey('users.id'))
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey('users.id'))

class MLExperiment(Base):
    __tablename__ = 'ml_experiments'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    clean_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey('dataset_versions.id'))
    target_column: Mapped[str]
    problem_type: Mapped[str]
    model_type: Mapped[str]
    model_parameters: Mapped[dict] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON)
    baseline_metrics: Mapped[Optional[dict]] = mapped_column(JSON)
    degradation: Mapped[Optional[dict]] = mapped_column(JSON)
    random_seed: Mapped[int]
    test_size: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))

class SimulationRun(Base):
    __tablename__ = 'simulation_runs'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_version_id: Mapped[int] = mapped_column(ForeignKey('dataset_versions.id'))
    parameters: Mapped[dict] = mapped_column(JSON)
    original_quality_score: Mapped[Optional[float]]
    simulated_quality_score: Mapped[Optional[float]]
    quality_delta: Mapped[Optional[float]]
    result_metrics: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))

class AdaptiveRule(Base):
    __tablename__ = 'adaptive_rules'

    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey('datasets.id'))
    column_name: Mapped[Optional[str]]
    rule_type: Mapped[str]
    threshold: Mapped[float]
    reference_value: Mapped[Optional[float]]
    observation_count: Mapped[int]
    evidence: Mapped[dict] = mapped_column(JSON)
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
