from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from sqlmodel import delete, func, select, update

from models import RefreshToken


class RefreshTokenRepository:
    """Handle refresh token database operations."""

    def __init__(
        self,
        session: AsyncSession,
    ):
        """Initialize the repository."""

        self.session = session

    async def get_by_hash(
        self,
        token_hash: str,
    ) -> RefreshToken | None:
        """Retrieve a refresh token by its hash."""

        result = await self.session.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash
            )
        )

        row = result.first()

        return row[0] if row is not None else None

    async def get_by_hash_for_update(
        self,
        token_hash: str,
    ) -> RefreshToken | None:
        """Retrieve a refresh token with row-level locking."""

        result = await self.session.execute(
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .with_for_update()
        )

        row = result.first()

        return row[0] if row is not None else None

    async def create(
        self,
        refresh_token: RefreshToken,
    ) -> RefreshToken:
        """Create a refresh token."""

        self.session.add(refresh_token)

        await self.session.flush()

        return refresh_token

    async def revoke(
        self,
        refresh_token: RefreshToken,
    ) -> RefreshToken:
        """Revoke a refresh token."""

        refresh_token.revoked = True

        self.session.add(refresh_token)

        await self.session.flush()

        return refresh_token

    async def revoke_all_by_user(
        self,
        user_id: int,
    ) -> None:
        """Revoke all active refresh tokens belonging to a user."""

        await self.session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked.is_(False),
            )
            .values(revoked=True)
        )

        await self.session.flush()

    async def delete_expired(self) -> int:
        """Delete expired, non-revoked refresh tokens."""

        result = await self.session.execute(
            delete(RefreshToken).where(
                RefreshToken.expires_at <= datetime.now(),
                RefreshToken.revoked.is_(False),
            )
        )

        await self.session.flush()

        return result.rowcount or 0

    async def delete_revoked_older_than(
        self,
        days: int,
    ) -> int:
        """Delete revoked refresh tokens older than the retention period."""

        cutoff = datetime.now() - timedelta(days=days)

        result = await self.session.execute(
            delete(RefreshToken).where(
                RefreshToken.revoked.is_(True),
                RefreshToken.created_at <= cutoff,
            )
        )

        await self.session.flush()

        return result.rowcount or 0

    async def count_active(self) -> int:
        """Count active and non-expired refresh tokens."""

        result = await self.session.execute(
            select(func.count()).select_from(RefreshToken).where(
                RefreshToken.revoked.is_(False),
                RefreshToken.expires_at > datetime.now(),
            )
        )

        return result.one()[0]

    async def commit(self):
        """Commit pending database changes."""

        await self.session.commit()

    async def rollback(self):
        """Rollback pending database changes."""

        await self.session.rollback()