from datetime import datetime, timezone
from fastapi import APIRouter, status, Response
from app.database.connection import health_check
from app.core.config import settings
from app.schemas.health import HealthResponse

router = APIRouter()

@router.get("/health", response_model=HealthResponse, status_code=status.HTTP_200_OK)
async def get_health(response: Response) -> HealthResponse:
    is_db_connected = await health_check()
    db_status = "connected" if is_db_connected else "unreachable"
    
    if not is_db_connected:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthResponse(
        status="healthy" if is_db_connected else "degraded",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        database=db_status,
        timestamp=datetime.now(timezone.utc)
    )

