from datetime import datetime, timedelta

from fastapi import HTTPException

from models import AuditAction, RefreshToken
from repositories import RefreshTokenRepository, UserRepository
from schemas import LoginRequest, TokenResponse
from services import AuditLogService
from utils import (
    DataNormalizer,
    JWTManager,
    PasswordManager,
    RefreshTokenManager,
)


class LoginService:
    """Handle user authentication and token generation."""

    def __init__(
        self,
        user_repository: UserRepository,
        refresh_token_repository: RefreshTokenRepository,
        normalizer: DataNormalizer,
        password_manager: PasswordManager,
        jwt_manager: JWTManager,
        refresh_token_manager: RefreshTokenManager,
        refresh_token_expire_days: int,
    ):
        """Initialize authentication dependencies."""

        self.user_repository = user_repository
        self.refresh_token_repository = refresh_token_repository
        self.normalizer = normalizer
        self.password_manager = password_manager
        self.jwt_manager = jwt_manager
        self.refresh_token_manager = refresh_token_manager
        self.refresh_token_expire_days = refresh_token_expire_days

        self.audit_log_service: AuditLogService | None = None

    async def _log_failed_login(
        self,
        user_id: int | None,
        description: str,
    ) -> None:
        """Record a failed login attempt."""

        if self.audit_log_service is not None:
            await self.audit_log_service.create(
                user_id=user_id,
                action=AuditAction.FAILED_LOGIN,
                description=description,
                success=False,
            )

    async def login(
        self,
        data: LoginRequest,
    ) -> TokenResponse:
        """Authenticate a user and generate access and refresh tokens."""

        login = self.normalizer.normalize_text(data.login)

        user = await self.user_repository.get_by_login(login)

        if user is None:
            await self._log_failed_login(
                user_id=None,
                description=f"Failed login attempt for '{login}'",
            )

            raise HTTPException(
                status_code=401,
                detail="Invalid credentials",
            )

        if not user.is_active:
            await self._log_failed_login(
                user_id=user.id,
                description=f"Login attempt for inactive user '{user.username}'",
            )

            raise HTTPException(
                status_code=403,
                detail="User account is inactive",
            )

        password_valid = await self.password_manager.verify_password(
            data.password,
            user.password_hash,
        )

        if not password_valid:
            await self._log_failed_login(
                user_id=user.id,
                description=f"Invalid password for user '{user.username}'",
            )

            raise HTTPException(
                status_code=401,
                detail="Invalid credentials",
            )

        if user.id is None:
            raise HTTPException(
                status_code=500,
                detail="User ID was not generated",
            )

        roles = await self.user_repository.get_roles(user.id)

        access_token = self.jwt_manager.create_access_token(
            user_id=user.id,
            roles=roles,
        )

        raw_refresh_token = self.refresh_token_manager.generate_token()

        token_hash = self.refresh_token_manager.hash_token(
            raw_refresh_token
        )

        expires_at = datetime.now() + timedelta(
            days=self.refresh_token_expire_days
        )

        refresh_token = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        try:
            await self.refresh_token_repository.create(refresh_token)
            await self.refresh_token_repository.commit()

        except Exception:
            await self.refresh_token_repository.rollback()

            raise HTTPException(
                status_code=500,
                detail="Failed to create refresh token",
            )

        if self.audit_log_service is not None:
            await self.audit_log_service.create(
                user_id=user.id,
                action=AuditAction.LOGIN,
                description=f"User '{user.username}' successfully logged in",
                success=True,
            )

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            token_type="bearer",
        )