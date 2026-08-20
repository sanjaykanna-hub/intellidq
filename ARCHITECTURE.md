# IntelliDQ — Architecture Documentation

> **Version**: 0.1.0
> **Last Updated**: 2026-08-19

---

## 1. Overview

IntelliDQ follows a **layered, service-oriented architecture** with clear separation of concerns. The system is designed to be maintainable, testable, and extensible. Each layer has a single responsibility.

```
┌──────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER                    │
│              React + Vite + Tailwind + Recharts           │
│  Login | Dashboard | Datasets | Quality | Anomalies | ... │
└─────────────────────────┬────────────────────────────────┘
                          │ HTTP (proxied /api/v1/...)
                          ▼
┌──────────────────────────────────────────────────────────┐
│                      API LAYER                            │
│                   FastAPI + Pydantic                      │
│  /auth | /datasets | /quality | /anomalies | /drift | ... │
│  Thin route handlers — validate input, call service       │
└─────────────────────────┬────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────┐
│                    SERVICE LAYER                           │
│              Business logic, orchestration                 │
│  profiler | quality_engine | anomaly_detector | drift ... │
│  Services are pure Python — no FastAPI dependencies       │
└────────────────┬─────────────────────────────────────────┘
                 │
     ┌───────────┼───────────┐
     ▼           ▼           ▼
┌─────────┐ ┌────────┐ ┌──────────┐
│Analysis │ │  ML    │ │Statistics│
│ Engine  │ │ Engine │ │  Engine  │
└─────────┘ └────────┘ └──────────┘
                 │
                 ▼
┌──────────────────────────────────────────────────────────┐
│                  REPOSITORY LAYER                          │
│              SQLAlchemy 2.0 + AsyncSession                 │
│  dataset_repository | analysis_repository | incident_repo │
│  All database access goes through repositories            │
└─────────────────────────┬────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────┐
│                    DATABASE LAYER                          │
│                    PostgreSQL 15                           │
│  15 normalized tables with foreign keys, indexes          │
└──────────────────────────────────────────────────────────┘
```

---

## 2. Component Architecture

### 2.1 FastAPI Application (`backend/app/main.py`)

- Single `FastAPI` instance created with `lifespan` context manager
- Lifespan creates upload directory, initializes logging, and verifies database connection
- Middleware stack:
  1. CORS middleware (from settings)
  2. Request logging middleware (assigns request_id, logs method/path/status/duration)
- Exception handlers registered for all custom exception types
- All routes registered via `api_router` (versioned under `/api/v1/`)

### 2.2 Configuration (`backend/app/core/config.py`)

Uses **Pydantic Settings v2** (`BaseSettings`). All configuration is read from environment variables or `.env` file. No hardcoded values. Key settings:

```python
DATABASE_URL         # PostgreSQL async connection string
REDIS_URL            # Redis connection string
SECRET_KEY           # JWT signing key (minimum 32 chars, randomly generated)
ACCESS_TOKEN_EXPIRE_MINUTES  # JWT TTL (default: 60)
UPLOAD_DIR           # Local file storage path
MAX_UPLOAD_SIZE_MB   # Upload size limit
ALLOWED_EXTENSIONS   # Permitted file types
BACKEND_CORS_ORIGINS # Allowed CORS origins
ENVIRONMENT          # development | production
```

### 2.3 Security (`backend/app/core/security.py`)

- **Password hashing**: passlib + bcrypt (cost factor 12)
- **JWT**: python-jose, HS256 algorithm
- **Token structure**: `{"sub": str(user_id), "email": email, "exp": ...}`
- **FastAPI dependency**: `get_current_user` extracts and validates the token, returns the `User` model instance
- **Authorization**: Dataset ownership checked in service layer before any operation

### 2.4 Database (`backend/app/database/connection.py`)

- **Engine**: SQLAlchemy 2.0 async engine using `asyncpg`
- **Session**: `AsyncSessionLocal` via `async_sessionmaker`
- **Dependency**: `get_db()` yields `AsyncSession`, auto-commits on success, rolls back on error
- **Sync engine**: Separate synchronous engine for Celery workers (workers cannot use async)
- **Migrations**: Alembic for all schema changes (never use `create_all()` in production)

### 2.5 Route Handlers (`backend/app/api/v1/`)

Route handlers are **thin**. They:
1. Receive the request (validated by Pydantic)
2. Extract authentication via dependency injection
3. Call the appropriate service function
4. Return the service result wrapped in a response schema

Route handlers do NOT contain:
- ML algorithms
- Data processing logic
- Complex business rules
- Direct database queries

### 2.6 Services (`backend/app/services/`)

Each service is a Python module with pure functions (or classes where state is needed). Services contain all business logic:

| Service | Responsibility |
|---|---|
| `profiler.py` | Column and dataset-level statistical profiling |
| `quality_engine.py` | 7-dimension quality scoring, IntelliDQ Quality Score |
| `anomaly_detector.py` | IsolationForest, LOF, DBSCAN with selection strategy |
| `drift_detector.py` | KS test, PSI, Jensen-Shannon, schema drift |
| `root_cause_analyzer.py` | Evidence-based hypothesis generation |
| `forecaster.py` | Time-series quality score prediction |
| `simulator.py` | Controlled dataset degradation (never modifies source) |
| `ml_impact_analyzer.py` | Model training, evaluation, clean vs. problematic comparison |
| `repair_engine.py` | Repair proposal, execution, new version creation |
| `lineage_tracker.py` | Transformation event recording |
| `incident_manager.py` | Automatic incident creation, severity classification |
| `recommendation_engine.py` | Evidence-based repair and investigation recommendations |

### 2.7 Repositories (`backend/app/repositories/`)

All database access is centralized in repositories. Services call repositories; routes do not access the database directly.

### 2.8 Background Workers (`backend/app/workers/tasks.py`)

In Phase 19, expensive operations are moved to Celery tasks:
- Dataset analysis (profiling + quality)
- Anomaly detection
- Drift detection
- ML experiments
- Repair execution

Until Phase 19, these run synchronously in the FastAPI process.

---

## 3. Database Design

### 3.1 Table Relationships

```
users
  ├── datasets (user_id FK)
  │     └── dataset_versions (dataset_id FK)
  │           ├── dataset_columns (version_id FK)
  │           ├── analysis_jobs (dataset_version_id FK)
  │           │     ├── quality_results (analysis_job_id FK)
  │           │     │     ├── quality_issues (quality_result_id FK)
  │           │     │     └── recommendations (quality_result_id FK)
  │           │     ├── anomaly_results (analysis_job_id FK)
  │           │     └── drift_results (analysis_job_id FK)
  │           ├── lineage_events (dataset_version_id FK)
  │           ├── repair_jobs (dataset_version_id FK)
  │           ├── ml_experiments (dataset_version_id FK)
  │           └── simulation_runs (dataset_version_id FK)
  └── incidents (dataset_id FK)
```

### 3.2 Naming Conventions

- Tables: plural snake_case (`dataset_versions`)
- Columns: snake_case (`null_pct`, `created_at`)
- Foreign keys: `referenced_table_singular_id` (`dataset_id`, `version_id`)
- Indexes: `ix_tablename_columnname`
- Unique constraints: `uq_tablename_columnname`

### 3.3 JSON Columns

JSON (`JSONB` in PostgreSQL) is used where the data structure is genuinely semi-structured:
- `stats` in `dataset_columns` (varies by column type)
- `evidence` in quality issues, drift results, incidents
- `parameters` in analysis jobs (varies by job type)
- `metrics` in ML experiments (varies by problem type)
- `proposed_actions` in repair jobs (variable-length list)

JSON is NOT used for data that can be meaningfully normalized (scores, counts, status codes).

---

## 4. API Design

### 4.1 Versioning

All endpoints are under `/api/v1/`. Version 2 would add `/api/v2/` without breaking v1.

### 4.2 Response Format

**Success**:
```json
{
  "data": { ... },
  "meta": { "total": 100, "page": 1, "page_size": 20 }
}
```

**Error**:
```json
{
  "error": "NotFoundException",
  "error_code": "DATASET_NOT_FOUND",
  "message": "Dataset with ID 42 was not found.",
  "request_id": "abc123"
}
```

### 4.3 Authentication

- `POST /api/v1/auth/register` — Create account
- `POST /api/v1/auth/login` — Get JWT access token
- `GET  /api/v1/auth/me` — Get current user profile

All protected routes require: `Authorization: Bearer <token>`

### 4.4 Endpoint Index

See `API.md` for the full endpoint reference.

---

## 5. Frontend Architecture

### 5.1 Component Hierarchy

```
App.jsx (Router + AuthProvider)
  └── AppLayout.jsx (Sidebar + TopBar)
        ├── Dashboard.jsx
        ├── Datasets.jsx
        ├── DatasetDetail.jsx
        │     ├── OverviewTab.jsx
        │     ├── ProfileTab.jsx
        │     ├── QualityTab.jsx
        │     ├── AnomaliesTab.jsx
        │     ├── DriftTab.jsx
        │     ├── MLImpactTab.jsx
        │     ├── SimulationsTab.jsx
        │     ├── RepairsTab.jsx
        │     ├── LineageTab.jsx
        │     └── IncidentsTab.jsx
        ├── Incidents.jsx
        └── Settings.jsx
```

### 5.2 State Management

- **Authentication state**: React Context (`AuthContext`) + localStorage
- **Server state**: Direct `useState` + `useEffect` with service calls (no Redux in initial version)
- **Form state**: Local `useState` in form components
- **Polling**: `usePolling` hook for job status polling

### 5.3 API Communication

All API calls go through the centralized `src/services/api.js` Axios instance. Service modules (`authService`, `datasetService`, etc.) use this instance. Components call services, not Axios directly.

### 5.4 Data Integrity Principle

**The frontend never invents analytical values.** Every number displayed to the user must come from:
```
Dataset → Analysis Engine → Database → FastAPI → React
```

When data is unavailable, the UI shows explicit empty states, never placeholder numbers.

---

## 6. Security Architecture

See `SECURITY.md` for the full security specification.

Key points:
- Files are stored with generated UUIDs as filenames (never original names)
- Upload directory is outside the web root
- File validation: extension whitelist, MIME type check, size limit, encoding validation, structure validation
- JWT secret is a randomly generated 64-byte hex string
- Passwords are never logged, stored in plaintext, or transmitted
- All SQL goes through SQLAlchemy ORM (no raw SQL in application code)
- User can only access their own datasets (enforced in service layer)

---

## 7. Data Quality Engine Design

See `DATA_QUALITY.md` for the full methodology.

### 7.1 Quality Score Formula

The IntelliDQ Quality Score is a **weighted composite score** (0–100):

```
Quality Score = Σ(dimension_score_i × weight_i) / Σ(weight_i)

Default weights:
  Completeness       : 0.25
  Validity           : 0.20
  Consistency        : 0.15
  Uniqueness         : 0.15
  Freshness          : 0.10
  Distribution Health: 0.10
  ML Readiness       : 0.05
```

This formula is **IntelliDQ's internal proprietary metric**. It is not claimed to be an industry standard. Weights are configurable by administrators.

---

## 8. ML Engine Design

See `ML_METHODS.md` for the full ML methodology.

### 8.1 Anomaly Detection Algorithm Selection

| Condition | Algorithm |
|---|---|
| n_samples < 500 | LOF |
| n_samples >= 500, n_features <= 10 | Isolation Forest |
| n_features > 10 | Isolation Forest |
| Dense clusters expected | DBSCAN |
| Default | Isolation Forest |

All algorithms use fixed random seeds for reproducibility. Algorithm choice, parameters, and reasoning are stored in the database.

---

## 9. Background Job Architecture (Phase 19)

```
FastAPI  →  create AnalysisJob (status=QUEUED)  →  enqueue Celery task
                    │
                    ▼
           React polls GET /api/v1/jobs/{id}
                    │
                    ▼
           Celery Worker:
             update job (status=RUNNING)
             execute analysis
             save results to PostgreSQL
             update job (status=COMPLETED)
                    │
                    ▼
           React poll returns COMPLETED
           React fetches results
```

Job statuses: `QUEUED` → `RUNNING` → `COMPLETED` | `FAILED` | `CANCELLED`

---

## 10. Change History

| Version | Date | Changes |
|---|---|---|
| 0.1.0 | 2026-08-19 | Initial architecture document — Phase 0/1 foundation |

---

*This document is updated whenever architecture changes. See CHANGELOG.md for the full project history.*
