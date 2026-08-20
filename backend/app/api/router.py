"""
API router — aggregates all versioned route handlers under /api/v1/

Add new routers here as phases are completed.
Keep imports alphabetically ordered within each phase group.
"""
from fastapi import APIRouter

from app.api.v1 import auth, health

api_router = APIRouter(prefix="/api/v1")

# ── Phase 1: Foundation ───────────────────────────────────────────────
api_router.include_router(health.router, tags=["Health"])

# ── Phase 3: Authentication ───────────────────────────────────────────
api_router.include_router(auth.router)

# ── Phase 4: Dataset management ───────────────────────────────────────
from app.api.v1 import datasets
api_router.include_router(datasets.router)


from app.api.v1 import analysis, incidents
api_router.include_router(analysis.router)
api_router.include_router(incidents.router)


