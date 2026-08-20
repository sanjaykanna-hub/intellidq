# IntelliDQ — Adaptive Data Quality & ML Monitoring Platform

> **Detect. Diagnose. Predict. Simulate. Repair. Verify.**

IntelliDQ is a production-oriented data observability and ML impact intelligence platform that helps organizations determine whether their datasets are trustworthy and whether poor data quality can negatively affect downstream machine-learning systems.

---

## What IntelliDQ Does

IntelliDQ does **not** simply report data-quality problems. It:

- **Detects** — Finds missing values, type violations, duplicates, anomalies
- **Diagnoses** — Root-cause analysis with statistical evidence
- **Predicts** — Forecasts quality degradation using historical trends
- **Simulates** — What-if scenarios for controlled quality degradation
- **Recommends** — Evidence-based corrective actions
- **Repairs** — Controlled data repair with version control
- **Verifies** — Before/after quality comparison after repair
- **Monitors** — Continuous data drift and quality tracking

---

## Quick Start

### Prerequisites

- Docker Desktop (or Docker Engine + Docker Compose)
- Git

### 1. Clone and configure

```bash
git clone https://github.com/your-org/intellidq.git
cd intellidq

# Copy and configure environment
cp .env.example .env
# Edit .env: set SECRET_KEY to a randomly generated value
# Generate: python -c "import secrets; print(secrets.token_hex(64))"
```

### 2. Start all services

```bash
docker compose up -d
```

This starts:
- **PostgreSQL 15** on port 5432
- **Redis 7** on port 6379
- **FastAPI backend** on port 8000
- **Vite frontend** on port 5173
- **Celery worker** (background jobs)

### 3. Verify

```bash
# Check backend health
curl http://localhost:8000/api/v1/health

# Open the application
open http://localhost:5173
```

### 4. Run database migrations

```bash
docker compose exec backend alembic upgrade head
```

---

## Development Setup (Without Docker)

### Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp ../.env.example .env
# Edit .env with your local PostgreSQL/Redis connection strings

# Run migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

---

## Running Tests

### Backend Tests

```bash
cd backend
pytest tests/ -v --cov=app --cov-report=term-missing
```

### Frontend Tests

```bash
cd frontend
npm run test
```

---

## Project Structure

```
intellidq/
├── backend/              # FastAPI Python application
│   ├── app/
│   │   ├── api/v1/       # Route handlers (thin)
│   │   ├── core/         # Config, logging, security, exceptions
│   │   ├── database/     # SQLAlchemy connection + migrations
│   │   ├── models/       # ORM models
│   │   ├── repositories/ # Data access layer
│   │   ├── schemas/      # Pydantic request/response models
│   │   ├── services/     # Business logic
│   │   └── workers/      # Celery tasks
│   ├── tests/
│   ├── alembic/
│   └── requirements.txt
│
├── frontend/             # React + Vite application
│   ├── src/
│   │   ├── components/   # Reusable UI components
│   │   ├── context/      # React context (auth)
│   │   ├── hooks/        # Custom hooks
│   │   ├── layouts/      # Page layouts
│   │   ├── pages/        # Route-level pages
│   │   ├── services/     # API client modules
│   │   └── utils/        # Helpers
│   └── package.json
│
├── docker-compose.yml
├── .env.example
├── PROJECT_PLAN.md       # Requirements, phases, risks
├── ARCHITECTURE.md       # System design
├── API.md                # API reference
├── DATABASE.md           # Database schema documentation
├── DATA_QUALITY.md       # Quality engine methodology
├── ML_METHODS.md         # ML algorithm documentation
├── SECURITY.md           # Security specification
└── CHANGELOG.md          # Version history
```

---

## Documentation

| Document | Contents |
|---|---|
| [PROJECT_PLAN.md](PROJECT_PLAN.md) | Requirements, phases, risks |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design, component architecture |
| [API.md](API.md) | REST API endpoint reference |
| [DATABASE.md](DATABASE.md) | Database schema, relationships |
| [DATA_QUALITY.md](DATA_QUALITY.md) | Quality score methodology |
| [ML_METHODS.md](ML_METHODS.md) | ML algorithm documentation |
| [SECURITY.md](SECURITY.md) | Security specification |
| [CHANGELOG.md](CHANGELOG.md) | Version history |

---

## Current Status

**Phase 1 — Project Foundation**: In progress

See [PROJECT_PLAN.md](PROJECT_PLAN.md) for the complete 26-phase development roadmap.

---

## License

Proprietary — All rights reserved.
