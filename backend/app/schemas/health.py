from datetime import datetime
from pydantic import BaseModel, Field

class HealthResponse(BaseModel):
    status: str = Field(..., description="Overall status of the service (healthy or degraded)")
    version: str = Field(..., description="Application version")
    environment: str = Field(..., description="Environment name")
    database: str = Field(..., description="Database connection status (connected or unreachable)")
    timestamp: datetime = Field(..., description="ISO 8601 UTC timestamp of the health check")
