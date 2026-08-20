"""
Authentication API endpoints.

Route handlers are deliberately thin:
  receive → validate (Pydantic) → call service → return response

No business logic lives here.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.database_models import User
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(
    request: UserRegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    Create a new IntelliDQ user account.

    - **email**: Must be a valid, unique email address
    - **password**: Minimum 8 characters
    - **full_name**: Your display name

    Returns the created user profile. Password is never returned.
    """
    service = AuthService(db)
    return await service.register(
        email=request.email,
        password=request.password,
        full_name=request.full_name,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and receive a JWT token",
)
async def login(
    request: UserLoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Authenticate with email and password.

    Returns a JWT access token. Use it as:
    ```
    Authorization: Bearer <access_token>
    ```
    """
    service = AuthService(db)
    return await service.login(
        email=request.email,
        password=request.password,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """
    Return the profile of the currently authenticated user.

    Requires a valid JWT token in the `Authorization: Bearer` header.
    """
    return current_user
