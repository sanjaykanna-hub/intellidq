"""
Authentication service — business logic for user registration and login.

Design decisions:
- Email is normalised to lowercase on both register and login.
- Password hashing uses bcrypt (cost factor 12) via passlib.
- Login always calls verify_password regardless of whether the user exists,
  preventing timing-based user-enumeration attacks.
- Passwords and password hashes are NEVER returned in any response.
"""
from datetime import timedelta
from typing import Optional

import structlog

from app.core.config import settings
from app.core.exceptions import UnauthorizedException, ValidationException
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.database_models import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse, UserResponse
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)

# A pre-computed bcrypt hash used during the dummy verify step.
# This prevents timing attacks when the user email does not exist.
# (passlib.verify is still called so timing is consistent.)
_DUMMY_HASH = "$2b$12$KIXqDIUflxDlnZsxwXGcQuKnk2Fl4FhfAMp5MoVUW1qLzxTnO.Xzq"


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    # ── Registration ───────────────────────────────────────────────────

    async def register(
        self,
        email: str,
        password: str,
        full_name: str,
    ) -> UserResponse:
        """
        Register a new user account.

        Steps:
        1. Normalise and validate email uniqueness.
        2. Hash the password with bcrypt.
        3. Persist the user.
        4. Return UserResponse (no password fields).
        """
        if await self.user_repo.email_exists(email):
            raise ValidationException(
                f"An account with email '{email.lower().strip()}' already exists."
            )

        password_hash = hash_password(password)
        user = await self.user_repo.create(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
        )

        logger.info("user_registered", user_id=user.id, email=user.email)
        return UserResponse.model_validate(user)

    # ── Login ──────────────────────────────────────────────────────────

    async def login(self, email: str, password: str) -> TokenResponse:
        """
        Authenticate a user and return a JWT access token.

        Security notes:
        - Always calls verify_password whether or not the user exists,
          so response time is constant regardless of email validity.
        - The error message does not reveal whether the email or password
          was wrong (prevents enumeration).
        - Inactive users are rejected after verification (not before).
        """
        user: Optional[User] = await self.user_repo.get_by_email(email)

        # Always verify to prevent timing-based email enumeration
        hash_to_check = user.password_hash if user else _DUMMY_HASH
        password_valid = verify_password(password, hash_to_check)

        if not user or not password_valid or not user.is_active:
            raise UnauthorizedException("Invalid email or password.")

        token = create_access_token(
            data={"user_id": user.id, "email": user.email},
            expires_delta=timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            ),
        )

        logger.info("user_login_success", user_id=user.id)

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            user=UserResponse.model_validate(user),
        )

    # ── Profile ────────────────────────────────────────────────────────

    async def get_profile(self, user_id: int) -> UserResponse:
        """Return the profile of the currently authenticated user."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise UnauthorizedException("User account not found.")
        return UserResponse.model_validate(user)
