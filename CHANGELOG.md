# IntelliDQ — Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
This project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Initial project scaffold (Phase 0 — Requirement Analysis)
- PROJECT_PLAN.md — Product goals, functional/non-functional requirements, development phases
- ARCHITECTURE.md — System architecture, component design, database design
- docker-compose.yml — PostgreSQL 15, Redis 7, FastAPI backend, Vite frontend, Celery worker
- .env.example — Environment variable template
- Backend foundation: FastAPI application skeleton, Pydantic Settings, structured logging, custom exceptions, JWT security
- Database: SQLAlchemy 2.0 async models for all 15 tables, Alembic configuration
- Frontend foundation: React 18 + Vite + Tailwind CSS v3 application shell
- React Router v6 with protected routes and AuthContext
- Health check endpoint: GET /api/v1/health
- API layer skeleton with versioned routing under /api/v1/
- First test suite: health endpoint tests with pytest-asyncio

---

## [0.1.0] — 2026-08-19 (Phase 0 + Phase 1)

### Foundation
- Repository initialized
- Project structure established
- Development environment configured (Docker Compose)

---

*Entries are added as features are implemented. Each phase produces at least one changelog entry.*
