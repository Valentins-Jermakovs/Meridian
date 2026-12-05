from fastapi import HTTPException

from models import AuditAction
from repositories import RefreshTokenRepository
from schemas import TokenCleanupResponse
from services import AuditLogService


class TokenCleanupService:
    """Remove expired and old revoked refresh tokens."""

    def __init__(
        self,
        refresh_token_repository: RefreshTokenRepository,
        revoked_retention_days: int = 30,
    ):
        """Initialize the token cleanup service."""

        self.refresh_token_repository = refresh_token_repository
        self.revoked_retention_days = revoked_retention_days
        self.audit_log_service: AuditLogService | None = None

    async def cleanup(self) -> TokenCleanupResponse:
        """Delete expired and old revoked refresh tokens."""

        try:
            expired_count = await self.refresh_token_repository.delete_expired()

            revoked_count = (
                await self.refresh_token_repository.delete_revoked_older_than(
                    self.revoked_retention_days
                )
            )

            await self.refresh_token_repository.commit()

        except Exception:
            await self.refresh_token_repository.rollback()

            raise HTTPException(
                status_code=500,
                detail="Failed to clean up refresh tokens",
            )

        if self.audit_log_service is not None:
            try:
                await self.audit_log_service.create(
                    user_id=None,
                    action=AuditAction.TOKEN_CLEANUP,
                    description=(
                        f"Token cleanup: {expired_count} expired, "
                        f"{revoked_count} old revoked tokens removed"
                    ),
                    success=True,
                )

            except HTTPException:
                pass

        return TokenCleanupResponse(
            expired_deleted=expired_count,
            revoked_deleted=revoked_count,
        )