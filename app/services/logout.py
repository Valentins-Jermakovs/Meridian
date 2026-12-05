from fastapi import HTTPException

from models import AuditAction
from repositories import RefreshTokenRepository
from schemas import RefreshTokenRequest
from services import AuditLogService
from utils import RefreshTokenManager


class LogoutService:
    """Handle user logout and refresh token revocation."""

    def __init__(
        self,
        refresh_token_repository: RefreshTokenRepository,
        refresh_token_manager: RefreshTokenManager,
    ):
        """Initialize the logout service."""

        self.refresh_token_repository = refresh_token_repository
        self.refresh_token_manager = refresh_token_manager

        self.audit_log_service: AuditLogService | None = None

    async def _log_audit_event(
        self,
        user_id: int | None,
        action: AuditAction,
        description: str,
        success: bool = True,
    ) -> None:
        """Record a logout event."""

        if self.audit_log_service is not None:
            await self.audit_log_service.create(
                user_id=user_id,
                action=action,
                description=description,
                success=success,
            )

    async def logout(
        self,
        data: RefreshTokenRequest,
    ) -> None:
        """Revoke the current refresh token."""

        try:
            token_hash = self.refresh_token_manager.hash_token(
                data.refresh_token
            )

            refresh_token = await self.refresh_token_repository.get_by_hash(
                token_hash
            )

            if refresh_token is None:
                await self._log_audit_event(
                    user_id=None,
                    action=AuditAction.LOGOUT,
                    description="Logout failed: invalid refresh token",
                    success=False,
                )

                raise HTTPException(
                    status_code=401,
                    detail="Invalid refresh token",
                )

            if refresh_token.revoked:
                await self._log_audit_event(
                    user_id=refresh_token.user_id,
                    action=AuditAction.LOGOUT,
                    description="Logout failed: refresh token already revoked",
                    success=False,
                )

                raise HTTPException(
                    status_code=401,
                    detail="Refresh token already revoked",
                )

            await self.refresh_token_repository.revoke(refresh_token)
            await self.refresh_token_repository.commit()

            await self._log_audit_event(
                user_id=refresh_token.user_id,
                action=AuditAction.LOGOUT,
                description="User successfully logged out",
            )

        except HTTPException:
            raise

        except Exception:
            await self.refresh_token_repository.rollback()

            raise HTTPException(
                status_code=500,
                detail="Failed to logout",
            )

    async def logout_all(
        self,
        user_id: int,
    ) -> None:
        """Revoke all refresh tokens belonging to a user."""

        try:
            await self.refresh_token_repository.revoke_all_by_user(user_id)
            await self.refresh_token_repository.commit()

            await self._log_audit_event(
                user_id=user_id,
                action=AuditAction.LOGOUT_ALL,
                description="User successfully logged out from all sessions",
            )

        except Exception:
            await self.refresh_token_repository.rollback()

            raise HTTPException(
                status_code=500,
                detail="Failed to logout from all sessions",
            )