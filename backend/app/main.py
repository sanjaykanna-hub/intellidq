"""
IntelliDQ FastAPI application entry point.

Responsibilities:
- Create the FastAPI application instance
- Configure lifespan (startup / shutdown hooks)
- Register middleware (CORS, request logging)
- Register exception handlers
- Mount the versioned API router

Business logic lives in services/, not here.
"""
import os
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import IntelliDQException, exception_handler
from app.core.logging import RequestLoggingMiddleware, configure_logging
from app.database.connection import init_db

configure_logging(level=settings.LOG_LEVEL, environment=settings.ENVIRONMENT)
logger = structlog.get_logger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application startup and shutdown lifecycle.

    Startup:
    - Create upload directory if it doesn't exist
    - In development: auto-create tables via SQLAlchemy
      (production uses Alembic migrations only)
    - Log startup event

    Shutdown:
    - Log shutdown event (connections are closed by SQLAlchemy engine)
    """
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    if settings.ENVIRONMENT in ("development", "testing"):
        await init_db()
        logger.info("database_initialized", env=settings.ENVIRONMENT)

    logger.info("application_startup", version=settings.APP_VERSION, env=settings.ENVIRONMENT)
    yield
    logger.info("application_shutdown")


# ── Application ───────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "IntelliDQ — Adaptive Data Quality & ML Monitoring Platform.\n\n"
        "**Detect. Diagnose. Predict. Simulate. Repair. Verify.**\n\n"
        "All endpoints under `/api/v1/` require `Authorization: Bearer <token>` "
        "except `/api/v1/auth/register`, `/api/v1/auth/login`, and `/api/v1/health`."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ── Middleware ────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)


# ── Exception Handlers ────────────────────────────────────────────────

app.add_exception_handler(IntelliDQException, exception_handler)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """
    Handle Pydantic request validation errors (HTTP 422).
    Returns our standard error envelope instead of FastAPI's default format.
    """
    request_id = structlog.contextvars.get_contextvars().get("request_id", "unknown")
    errors = exc.errors()
    # Build a readable message from the first error
    first = errors[0] if errors else {}
    field = " → ".join(str(loc) for loc in first.get("loc", []))
    msg = first.get("msg", "Validation error")
    human_message = f"Validation error on field '{field}': {msg}" if field else msg

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": True,
            "error_code": "VALIDATION_ERROR",
            "message": human_message,
            "detail": errors,
            "request_id": request_id,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """
    Catch-all for unhandled exceptions.
    Logs the full traceback server-side; returns a safe generic message to the client.
    Never exposes internal details or stack traces.
    """
    import traceback
    request_id = structlog.contextvars.get_contextvars().get("request_id", "unknown")
    logger.error(
        "unhandled_exception",
        error=str(exc),
        traceback=traceback.format_exc(),
        request_id=request_id,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": True,
            "error_code": "INTERNAL_ERROR",
            "message": "An internal error occurred. Please try again or contact support.",
            "request_id": request_id,
        },
    )


# ── Routes ────────────────────────────────────────────────────────────

app.include_router(api_router)


@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to Swagger docs."""
    return RedirectResponse(url="/docs")
