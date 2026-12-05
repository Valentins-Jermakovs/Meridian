from sqlalchemy.ext.asyncio import AsyncSession

from sqlmodel import func, select

from models import AuditAction, AuditLog


class AuditLogRepository:
    """Handle audit log database operations."""

    def __init__(
        self,
        session: AsyncSession,
    ):
        """Initialize the repository."""

        self.session = session

    def _apply_filters(
        self,
        statement,
        query: str | None = None,
        user_id: int | None = None,
        action: AuditAction | None = None,
        success: bool | None = None,
    ):
        """Apply optional filters to an audit log query."""

        if query:
            statement = statement.where(
                AuditLog.description.ilike(f"%{query.strip()}%")
            )

        if user_id is not None:
            statement = statement.where(
                AuditLog.user_id == user_id
            )

        if action is not None:
            statement = statement.where(
                AuditLog.action == action
            )

        if success is not None:
            statement = statement.where(
                AuditLog.success == success
            )

        return statement

    async def create(
        self,
        audit_log: AuditLog,
    ) -> AuditLog:
        """Create an audit log entry."""

        self.session.add(audit_log)

        await self.session.flush()
        await self.session.refresh(audit_log)

        return audit_log

    async def search(
        self,
        query: str | None = None,
        user_id: int | None = None,
        action: AuditAction | None = None,
        success: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        """Search audit logs with filters and pagination."""

        filters = {
            "query": query,
            "user_id": user_id,
            "action": action,
            "success": success,
        }

        statement = self._apply_filters(
            select(AuditLog),
            **filters,
        )

        count_statement = self._apply_filters(
            select(func.count()).select_from(AuditLog),
            **filters,
        )

        count_result = await self.session.execute(count_statement)
        total = count_result.one()[0]

        statement = (
            statement
            .order_by(AuditLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.session.execute(statement)
        logs = [row[0] for row in result.all()]

        return logs, total

    async def export(
        self,
        query: str | None = None,
        user_id: int | None = None,
        action: AuditAction | None = None,
        success: bool | None = None,
    ) -> list[AuditLog]:
        """Export audit logs with optional filters."""

        statement = self._apply_filters(
            select(AuditLog),
            query=query,
            user_id=user_id,
            action=action,
            success=success,
        )

        statement = statement.order_by(
            AuditLog.created_at.desc()
        )

        result = await self.session.execute(statement)

        return [row[0] for row in result.all()]

    async def get_by_id(
        self,
        audit_id: int,
    ) -> AuditLog | None:
        """Retrieve an audit log entry by ID."""

        result = await self.session.execute(
            select(AuditLog).where(
                AuditLog.id == audit_id
            )
        )

        row = result.one_or_none()

        return row[0] if row is not None else None

    async def commit(self):
        """Commit pending database changes."""

        await self.session.commit()

    async def rollback(self):
        """Rollback pending database changes."""

        await self.session.rollback()