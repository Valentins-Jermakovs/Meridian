import csv
import io

from math import ceil

from fastapi import HTTPException

from models import AuditAction, AuditLog
from repositories import AuditLogRepository
from schemas import (
    AuditLogListItem,
    AuditLogListResponse,
)

from config.redis import get_redis_cache


class AuditLogService:
    """Create, search, cache, and export audit log entries."""

    def __init__(
        self,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        """Initialize the audit log service."""

        self.audit_log_repository = audit_log_repository
        self.redis_cache = get_redis_cache()

    async def create(
        self,
        user_id: int | None,
        action: AuditAction,
        description: str,
        success: bool = True,
    ) -> AuditLog:
        """Create and save an audit log entry."""

        try:
            audit_log = AuditLog(
                user_id=user_id,
                action=action,
                description=description,
                success=success,
            )

            audit_log = await self.audit_log_repository.create(audit_log)

            await self.audit_log_repository.commit()

            return audit_log

        except Exception:
            await self.audit_log_repository.rollback()

            raise HTTPException(
                status_code=500,
                detail="Failed to create audit log",
            ) from None

    async def search(
        self,
        query: str | None = None,
        user_id: int | None = None,
        action: AuditAction | None = None,
        success: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> AuditLogListResponse:
        """Search audit logs with pagination and Redis caching."""

        if page < 1:
            raise HTTPException(
                status_code=400,
                detail="Page must be greater than 0",
            )

        if page_size < 1:
            raise HTTPException(
                status_code=400,
                detail="Page size must be greater than 0",
            )

        if page_size > 100:
            raise HTTPException(
                status_code=400,
                detail="Page size cannot exceed 100",
            )

        query = query.strip() if query else None
        query = query or None

        success_key = (
            str(success).lower()
            if success is not None
            else "all"
        )

        cache_key = (
            f"audit:search:{query or 'all'}:"
            f"{user_id if user_id is not None else 'all'}:"
            f"{action.value if action is not None else 'all'}:"
            f"{success_key}:"
            f"{page}:{page_size}"
        )

        cached_result = await self.redis_cache.get(cache_key)

        if cached_result is not None:
            return AuditLogListResponse.model_validate(cached_result)

        logs, total = await self.audit_log_repository.search(
            query=query,
            user_id=user_id,
            action=action,
            success=success,
            page=page,
            page_size=page_size,
        )

        items = [
            AuditLogListItem(
                id=log.id,
                user_id=log.user_id,
                action=log.action,
                description=log.description,
                success=log.success,
                created_at=log.created_at,
            )
            for log in logs
            if log.id is not None
        ]

        response = AuditLogListResponse(
            items=items,
            page=page,
            page_size=page_size,
            total=total,
            pages=ceil(total / page_size),
        )

        await self.redis_cache.set(
            cache_key,
            response.model_dump(mode="json"),
            ttl=5,
        )

        return response

    async def export_csv(
        self,
        query: str | None = None,
        user_id: int | None = None,
        action: AuditAction | None = None,
        success: bool | None = None,
    ) -> bytes:
        """Export filtered audit logs as a UTF-8 CSV file."""

        query = query.strip() if query else None
        query = query or None

        try:
            logs = await self.audit_log_repository.export(
                query=query,
                user_id=user_id,
                action=action,
                success=success,
            )

            output = io.StringIO(newline="")

            writer = csv.writer(
                output,
                delimiter=";",
                quoting=csv.QUOTE_MINIMAL,
                lineterminator="\n",
            )

            writer.writerow(
                [
                    "ID",
                    "User ID",
                    "Action",
                    "Description",
                    "Success",
                    "Created At",
                ]
            )

            for log in logs:
                description = log.description

                # Prevent CSV formula injection.
                if description.startswith(("=", "+", "-", "@")):
                    description = "'" + description

                writer.writerow(
                    [
                        log.id,
                        log.user_id,
                        log.action.value,
                        description,
                        str(log.success).lower(),
                        log.created_at.isoformat(sep=" "),
                    ]
                )

            return ("\ufeff" + output.getvalue()).encode("utf-8")

        except Exception:
            raise HTTPException(
                status_code=500,
                detail="Failed to export audit log",
            ) from None