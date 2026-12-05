from datetime import datetime, timedelta

from fastapi import HTTPException

from models import AuditAction, RefreshToken
from repositories import RefreshTokenRepository, UserRepository
from schemas import RefreshTokenRequest, TokenResponse
from services import AuditLogService
from utils import JWTManager, RefreshTokenManager


class RefreshTokenService:
    """Validate and rotate refresh tokens."""

    def __init__(
        self,
        user_repository: UserRepository,
        refresh_token_repository: RefreshTokenRepository,
        jwt_manager: JWTManager,
        refresh_token_manager: RefreshTokenManager,
        refresh_token_expire_days: int,
    ):
        """Initialize the refresh token service."""

        self.user_repository = user_repository
        self.refresh_token_repository = refresh_token_repository
        self.jwt_manager = jwt_manager
        self.refresh_token_manager = refresh_token_manager
        self.refresh_token_expire_days = refresh_token_expire_days

        self.audit_log_service: AuditLogService | None = None

    async def _log_audit_event(
        self,
        user_id: int | None,
        action: AuditAction,
        description: str,
        success: bool = True,
    ) -> None:
        """Record a refresh token event."""

        if self.audit_log_service is not None:
            await self.audit_log_service.create(
                user_id=user_id,
                action=action,
                description=description,
                success=success,
            )

    async def rotate(
        self,
        data: RefreshTokenRequest,
    ) -> TokenResponse:
        """Validate and rotate a refresh token."""

        try:
            token_hash = self.refresh_token_manager.hash_token(
                data.refresh_token
            )

            stored_token = (
                await self.refresh_token_repository.get_by_hash_for_update(
                    token_hash
                )
            )

            if stored_token is None:
                raise HTTPException(
                    status_code=401,
                    detail="Invalid refresh token",
                )

            if stored_token.revoked:
                await self.refresh_token_repository.revoke_all_by_user(
                    stored_token.user_id
                )
                await self.refresh_token_repository.commit()

                await self._log_audit_event(
                    user_id=stored_token.user_id,
                    action=AuditAction.TOKEN_REUSE,
                    description="Refresh token reuse detected",
                    success=False,
                )

                raise HTTPException(
                    status_code=401,
                    detail="Refresh token reuse detected",
                )

            if stored_token.expires_at <= datetime.now():
                await self.refresh_token_repository.revoke(stored_token)
                await self.refresh_token_repository.commit()

                await self._log_audit_event(
                    user_id=stored_token.user_id,
                    action=AuditAction.REFRESH,
                    description="Refresh token expired",
                    success=False,
                )

                raise HTTPException(
                    status_code=401,
                    detail="Refresh token expired",
                )

            user = await self.user_repository.get_by_id(
                stored_token.user_id
            )

            if user is None:
                await self._log_audit_event(
                    user_id=stored_token.user_id,
                    action=AuditAction.REFRESH,
                    description="Refresh token rotation failed: user not found",
                    success=False,
                )

                raise HTTPException(
                    status_code=401,
                    detail="User not found",
                )

            if not user.is_active:
                await self._log_audit_event(
                    user_id=user.id,
                    action=AuditAction.REFRESH,
                    description="Refresh token rotation failed: user account is inactive",
                    success=False,
                )

                raise HTTPException(
                    status_code=403,
                    detail="User account is inactive",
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

            new_refresh_token = self.refresh_token_manager.generate_token()

            new_token_hash = self.refresh_token_manager.hash_token(
                new_refresh_token
            )

            new_expires_at = datetime.now() + timedelta(
                days=self.refresh_token_expire_days
            )

            await self.refresh_token_repository.revoke(stored_token)

            new_refresh_token_model = RefreshToken(
                user_id=user.id,
                token_hash=new_token_hash,
                expires_at=new_expires_at,
            )

            await self.refresh_token_repository.create(
                new_refresh_token_model
            )

            await self.refresh_token_repository.commit()

            await self._log_audit_event(
                user_id=user.id,
                action=AuditAction.REFRESH,
                description="Refresh token rotated successfully",
            )

            return TokenResponse(
                access_token=access_token,
                refresh_token=new_refresh_token,
                token_type="bearer",
            )

        except HTTPException:
            raise

        except Exception:
            await self.refresh_token_repository.rollback()

            raise HTTPException(
                status_code=500,
                detail="Failed to rotate refresh token",
            )