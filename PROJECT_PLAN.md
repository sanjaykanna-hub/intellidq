# IntelliDQ — Project Plan

> **Full Name**: IntelliDQ — Adaptive Data Quality & ML Monitoring Platform
> **Tagline**: Detect. Diagnose. Predict. Simulate. Repair. Verify.
> **Version**: 0.1.0

---

## 1. Product Goals

IntelliDQ helps organizations determine whether their datasets are trustworthy and whether poor data quality can negatively affect downstream machine-learning systems.

The platform answers:
1. What is wrong with the data?
2. Where is the problem?
3. How serious is the problem?
4. Why might it have happened?
5. How has the problem changed over time?
6. Will data quality become worse?
7. How could the problem affect ML models?
8. What happens if the data gets even worse?
9. What should the user do?
10. Can the problem be repaired safely?
11. Did the repair actually improve the dataset?
12. Where did the data originate?
13. What changed between dataset versions?
14. Is the dataset currently safe for ML usage?

The platform does **not** merely detect problems. It follows the complete workflow:

```
Detect → Diagnose → Explain → Predict → Simulate → Recommend → Repair → Verify → Monitor
```

---

## 2. Functional Requirements

### 2.1 Must Have
- User authentication (register, login, JWT)
- Dataset upload (CSV, XLSX)
- File validation (extension, MIME, size, encoding, structure)
- Dataset versioning
- Automated data profiling (column-level and dataset-level statistics)
- Data quality engine (7 dimensions: Completeness, Validity, Consistency, Uniqueness, Freshness, Distribution Health, ML Readiness)
- IntelliDQ Quality Score (weighted composite, configurable)
- Anomaly detection (Isolation Forest, LOF, DBSCAN with algorithm selection strategy)
- Data drift detection (KS test, PSI, Jensen-Shannon divergence)
- Schema drift detection
- React dashboard (all analytical values from real computation)
- PostgreSQL database
- FastAPI REST API
- Pydantic v2 validation
- Docker + Docker Compose

### 2.2 High Priority
- Root-cause analysis (statistical/rule-based, evidence-based)
- ML Impact Analyzer (clean vs. problematic dataset comparison)
- What-If Simulator (controlled degradation, never modifies source)
- Auto Repair Engine (with approval workflow)
- Repair Verification (before/after quality comparison)
- Data Lineage tracking
- Incident Management (auto-generated, severity/status workflow)

### 2.3 Advanced
- Quality Forecasting (historical score trends, time-series prediction)
- Adaptive Quality Rules (learned from historical data)
- Celery + Redis background processing
- CI/CD (GitHub Actions)

### 2.4 Future
- LLM explanation layer (optional, receives verified analysis only)
- Cloud deployment
- Prometheus/Grafana monitoring
- JSON file support

---

## 3. Non-Functional Requirements

### Performance
- Dataset upload: support up to 100 MB files
- Analysis: synchronous for initial version, async via Celery in Phase 19
- API response time: <200ms for read endpoints, <500ms for analysis triggers
- Support moderate datasets in initial version (~1M rows with chunked processing path ready)

### Security
- Password hashing with bcrypt
- JWT authentication
- Dataset ownership enforcement (users see only their data)
- File upload validation (extension, MIME, size, encoding, no execution)
- Generated storage filenames (never trust uploaded filenames)
- CORS configuration
- Secrets via environment variables
- SQL injection protection via SQLAlchemy ORM
- No stack traces in API error responses

### Reliability
- Structured logging (request ID, user ID, dataset ID, job ID, duration, status)
- Job state tracking (QUEUED → RUNNING → COMPLETED/FAILED)
- Retry strategy for Celery workers (Phase 19)
- Health check endpoint
- Database connection pooling

### Maintainability
- Layered architecture: API → Service → Repository → Database
- Single responsibility per module
- No business logic in route handlers
- Pydantic schemas for all API contracts
- Comprehensive test coverage (unit + integration + API)

### Explainability
- Every quality score shows contributing factors
- Every anomaly result documents the algorithm and parameters
- Every recommendation includes evidence and reason
- Every root-cause hypothesis is labeled as "inferred" not "fact"
- ML results include model parameters and random seed

### Reproducibility
- ML experiments store: model type, hyperparameters, random seed, dataset version, metrics
- Analysis results are deterministic given the same inputs

---

## 4. Architecture

```
                         USER
                           │
                           ▼
                  ┌─────────────────┐
                  │ React Frontend  │
                  │ (Vite + Tailwind│
                  │  + Recharts)    │
                  └────────┬────────┘
                           │ HTTPS / /api proxy
                           ▼
                  ┌─────────────────┐
                  │    FastAPI      │
                  │   REST API      │
                  │  /api/v1/...    │
                  └────────┬────────┘
                           │ Pydantic Validation
                           ▼
                  ┌─────────────────┐
                  │ Service Layer   │
                  │ (Business Logic)│
                  └────────┬────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
 Data Quality          ML Engine          Statistics
 Engine                Engine              Engine
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │ Recommendation  │
                  │ & Intelligence  │
                  └────────┬────────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
      PostgreSQL        Redis           File Storage
          │                │              (local/S3)
          │                ▼
          │             Celery Worker
          │
          ▼
      Historical Data
          │
          ▼
   Monitoring / Lineage
```

See ARCHITECTURE.md for the full technical design.

---

## 5. Technology Stack

| Layer | Technology | Version |
|---|---|---|
| Frontend | React | 18.x |
| Frontend | Vite | 5.x |
| Frontend | React Router | 6.x |
| Frontend | Axios | 1.x |
| Frontend | Tailwind CSS | 3.x |
| Frontend | Recharts | 2.x |
| Frontend | Plotly.js | 2.x |
| Backend | Python | 3.11 |
| Backend | FastAPI | 0.111.x |
| Backend | Pydantic | 2.x |
| Backend | SQLAlchemy | 2.0.x |
| Backend | Alembic | 1.13.x |
| Data | Pandas | 2.x |
| Data | NumPy | 1.x |
| Data | SciPy | 1.x |
| ML | Scikit-learn | 1.4.x |
| Database | PostgreSQL | 15 |
| Cache/Queue | Redis | 7.x |
| Background | Celery | 5.x |
| Testing | Pytest | 8.x |
| Testing | pytest-asyncio | 0.23.x |
| Testing | httpx | 0.27.x |
| Frontend Test | Vitest | 1.x |
| DevOps | Docker | 24.x+ |
| DevOps | Docker Compose | 2.x |

---

## 6. Development Phases

| Phase | Name | Status |
|---|---|---|
| 0 | Requirement Analysis & Planning | ✅ Complete |
| 1 | Project Foundation | ✅ Complete |
| 2 | Database Models & Migrations | ✅ Complete |
| 3 | Authentication | ✅ Complete |
| 4 | Dataset Ingestion | ✅ Complete |
| 5 | Data Profiling Engine | ✅ Complete |
| 6 | Data Quality Engine | ✅ Complete |
| 7 | FastAPI Quality API + React Dashboard | ✅ Complete |
| 8 | Anomaly Detection | ✅ Complete |
| 9 | Drift Detection | ✅ Complete |
| 10 | Root Cause Analysis | ⏳ Pending |
| 11 | ML Impact Analyzer | ⏳ Pending |
| 12 | Quality Forecasting | ⏳ Pending |
| 13 | What-If Simulator | ⏳ Pending |
| 14 | Repair Engine | ⏳ Pending |
| 15 | Lineage | ⏳ Pending |
| 16 | Incident Management | ⏳ Pending |
| 17 | Recommendation Engine | ✅ Complete |
| 18 | Celery + Redis | ⏳ Pending |
| 19 | Security Hardening | ⏳ Pending |
| 20 | Testing | ⏳ Pending |
| 21 | Performance | ⏳ Pending |
| 22 | Docker Production | ⏳ Pending |
| 23 | CI/CD | ⏳ Pending |
| 24 | Deployment | ⏳ Pending |
| 25 | Final Engineering Audit | ⏳ Pending |

---

## 7. Risks

| Risk | Likelihood | Severity | Mitigation |
|---|---|---|---|
| Large CSV files cause memory issues | Medium | Medium | Chunked pandas reading, file size limits (100MB initial) |
| Scikit-learn models slow on large data | Medium | Low | Background Celery jobs (Phase 18) |
| Alembic migration conflicts | Low | Medium | One migration per phase, test before apply |
| Windows/Docker path issues | Low | Low | Use forward slashes, test bind mounts on Windows |
| JWT secret rotation | Low | High | Environment variable, rotation procedure documented |
| Pandas breaking changes | Low | Low | Pinned requirements.txt versions |
| Frontend build issues with Plotly | Medium | Low | Optional peer dep, graceful fallback |

---

## 8. Assumptions

1. The initial deployment is local development via Docker Compose.
2. PostgreSQL runs as a Docker service; no external database required.
3. File storage is local filesystem (`./uploads/`) for Phase 1–18. S3/cloud storage is a future enhancement.
4. Users will primarily upload CSV and XLSX files. JSON support is future work.
5. The application is single-tenant per deployment in the initial version.
6. LLM integration is out of scope for all implemented phases. It is documented as a future optional layer.
7. Quality score weights are configurable via database but not via UI in Phase 1 (admin configuration only).
8. The "Freshness" quality dimension requires batch metadata. Without it, freshness defaults to the file upload timestamp.

---

## 9. Definition of Done

A feature is complete only when:
- [ ] Code exists
- [ ] Tests exist and pass
- [ ] Error handling exists
- [ ] API endpoint exists (where required)
- [ ] Database integration exists (where required)
- [ ] UI integration exists (where required)
- [ ] Documentation is updated
- [ ] No known critical bugs remain

---

*Last updated: 2026-08-19*
*Maintained by: IntelliDQ Engineering Team*
