# IntelliDQ — API Reference

> **Base URL**: `/api/v1`
> **Authentication**: `Authorization: Bearer <JWT_TOKEN>` (all endpoints except /auth/*)
> **Content-Type**: `application/json` (except file uploads which use `multipart/form-data`)
> **Version**: 0.1.0

---

## Response Format

### Success

```json
{
  "id": 1,
  "name": "sales_data",
  ...
}
```

For paginated lists:
```json
{
  "items": [...],
  "total": 150,
  "page": 1,
  "page_size": 20
}
```

### Error

```json
{
  "error": "NotFoundException",
  "error_code": "DATASET_NOT_FOUND",
  "message": "Dataset with ID 42 was not found.",
  "request_id": "abc-123"
}
```

---

## Auth

### POST /auth/register
Register a new user account.

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "securepassword123",
  "full_name": "Jane Smith"
}
```

**Response 201**:
```json
{
  "id": 1,
  "email": "user@example.com",
  "full_name": "Jane Smith",
  "role": "analyst",
  "created_at": "2026-08-19T20:00:00Z"
}
```

---

### POST /auth/login
Authenticate and receive a JWT token.

**Request Body**:
```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response 200**:
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "full_name": "Jane Smith",
    "role": "analyst"
  }
}
```

---

### GET /auth/me
Get the currently authenticated user.

**Response 200**:
```json
{
  "id": 1,
  "email": "user@example.com",
  "full_name": "Jane Smith",
  "role": "analyst",
  "created_at": "2026-08-19T20:00:00Z"
}
```

---

## Datasets

### POST /datasets/upload
Upload a new dataset.

**Content-Type**: `multipart/form-data`

**Form Fields**:
- `file` (File, required) — CSV or XLSX file, max 100MB
- `name` (string, required) — Human-readable dataset name
- `description` (string, optional)

**Response 201**:
```json
{
  "dataset_id": 5,
  "version_id": 8,
  "name": "sales_q1_2026",
  "original_filename": "sales.csv",
  "row_count": 45000,
  "column_count": 12,
  "file_size_bytes": 2345678,
  "file_format": "csv",
  "created_at": "2026-08-19T20:00:00Z"
}
```

**Errors**:
- `413` — File exceeds maximum size
- `415` — Unsupported file type
- `422` — File validation failed (encoding, structure)

---

### GET /datasets
List all datasets for the current user.

**Query Params**:
- `page` (int, default 1)
- `page_size` (int, default 20, max 100)
- `status` (string: active|archived)

**Response 200**: paginated list of dataset summaries.

---

### GET /datasets/{id}
Get a single dataset with its latest version metadata.

---

### GET /datasets/{id}/versions
List all versions of a dataset.

---

### POST /datasets/{id}/analyze
Trigger analysis on a dataset version.

**Request Body**:
```json
{
  "version_id": 8,
  "detect_anomalies": true,
  "detect_drift": true,
  "reference_version_id": null,
  "missing_threshold": 0.20
}
```

**Response 202**:
```json
{
  "job_id": 42,
  "status": "queued",
  "message": "Analysis job queued successfully."
}
```

---

## Quality

### GET /datasets/{id}/quality
Get the latest quality result for a dataset version.

**Query Params**:
- `version_id` (int, optional — defaults to latest)

**Response 200**:
```json
{
  "overall_score": 78.4,
  "completeness_score": 85.2,
  "validity_score": 91.0,
  "consistency_score": 74.5,
  "uniqueness_score": 99.1,
  "freshness_score": 60.0,
  "distribution_health_score": 70.0,
  "ml_readiness_score": 65.3,
  "weights": { ... },
  "created_at": "2026-08-19T20:05:00Z"
}
```

---

### GET /datasets/{id}/quality/history
Get historical quality scores for trend analysis.

---

### GET /datasets/{id}/quality/issues
Get all quality issues for the latest analysis.

---

## Anomalies

### GET /datasets/{id}/anomalies
Get anomaly detection results.

---

## Drift

### GET /datasets/{id}/drift
Get drift detection results comparing two versions.

**Query Params**:
- `reference_version_id` (int, required)
- `current_version_id` (int, optional — defaults to latest)

---

## Simulations

### POST /simulations
Create a new what-if simulation.

**Request Body**:
```json
{
  "dataset_version_id": 8,
  "missing_value_pct": 0.10,
  "outlier_pct": 0.05,
  "duplicate_pct": 0.03,
  "drift_magnitude": 0.15,
  "category_corruption_pct": 0.0
}
```

---

### GET /simulations/{id}
Get simulation results.

---

## Repairs

### POST /repairs
Create a repair proposal for a dataset version.

### POST /repairs/{id}/approve
Approve a repair proposal and execute it.

### POST /repairs/{id}/verify
Run verification comparing original vs. repaired version.

---

## Lineage

### GET /datasets/{id}/lineage
Get the full lineage history for a dataset.

---

## Incidents

### GET /incidents
List all incidents for the current user's datasets.

**Query Params**:
- `severity` (string: low|medium|high|critical)
- `status` (string: open|investigating|resolved|closed)
- `dataset_id` (int)

### PATCH /incidents/{id}
Update incident status or resolution.

**Request Body**:
```json
{
  "status": "resolved",
  "resolution": "Missing values caused by upstream pipeline gap — backfilled."
}
```

---

## ML Impact

### POST /ml-impact/analyze
Run ML impact analysis comparing clean vs. problematic dataset.

**Request Body**:
```json
{
  "clean_version_id": 7,
  "problematic_version_id": 8,
  "target_column": "churn",
  "problem_type": "classification",
  "model_type": "random_forest",
  "test_size": 0.2,
  "random_seed": 42
}
```

---

## Health

### GET /health
Check service health.

**Response 200**:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "environment": "development",
  "database": "connected",
  "timestamp": "2026-08-19T20:00:00Z"
}
```

---

*This document is updated when API contracts change. See CHANGELOG.md for version history.*
