from fastapi import Request, status
from fastapi.responses import JSONResponse
import structlog

logger = structlog.get_logger(__name__)

class IntelliDQException(Exception):
    def __init__(self, message: str, error_code: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        super().__init__(self.message)

class DatabaseException(IntelliDQException):
    def __init__(self, message: str = "Database error occurred"):
        super().__init__(message, "DATABASE_ERROR", status.HTTP_500_INTERNAL_SERVER_ERROR)

class NotFoundException(IntelliDQException):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, "NOT_FOUND", status.HTTP_404_NOT_FOUND)

class UnauthorizedException(IntelliDQException):
    def __init__(self, message: str = "Unauthorized access"):
        super().__init__(message, "UNAUTHORIZED", status.HTTP_401_UNAUTHORIZED)

class ForbiddenException(IntelliDQException):
    def __init__(self, message: str = "Access forbidden"):
        super().__init__(message, "FORBIDDEN", status.HTTP_403_FORBIDDEN)

class ValidationException(IntelliDQException):
    def __init__(self, message: str = "Validation failed"):
        super().__init__(message, "VALIDATION_ERROR", status.HTTP_422_UNPROCESSABLE_ENTITY)

class FileUploadException(IntelliDQException):
    def __init__(self, message: str = "File upload failed"):
        super().__init__(message, "FILE_UPLOAD_ERROR", status.HTTP_400_BAD_REQUEST)

class FileTooLargeException(IntelliDQException):
    def __init__(self, message: str = "File size exceeds the limit"):
        super().__init__(message, "FILE_TOO_LARGE", status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

class UnsupportedFileTypeException(IntelliDQException):
    def __init__(self, message: str = "Unsupported file type"):
        super().__init__(message, "UNSUPPORTED_FILE_TYPE", status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)

class AnalysisException(IntelliDQException):
    def __init__(self, message: str = "Analysis job failed"):
        super().__init__(message, "ANALYSIS_ERROR", status.HTTP_500_INTERNAL_SERVER_ERROR)

class RepairException(IntelliDQException):
    def __init__(self, message: str = "Repair job failed"):
        super().__init__(message, "REPAIR_ERROR", status.HTTP_500_INTERNAL_SERVER_ERROR)

class SimulationException(IntelliDQException):
    def __init__(self, message: str = "Simulation job failed"):
        super().__init__(message, "SIMULATION_ERROR", status.HTTP_500_INTERNAL_SERVER_ERROR)

async def exception_handler(request: Request, exc: IntelliDQException) -> JSONResponse:
    request_id = structlog.contextvars.get_contextvars().get("request_id", "unknown")
    logger.error("handled_exception", error_code=exc.error_code, error_message=exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "error_code": exc.error_code,
            "message": exc.message,
            "request_id": request_id
        }
    )
