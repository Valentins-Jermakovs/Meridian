from datetime import datetime

from pydantic import BaseModel

from models import AuditAction


class AuditLogListItem(BaseModel):
    id: int
    user_id: int | None
    action: AuditAction
    description: str
    success: bool
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogListItem]
    page: int
    page_size: int
    total: int
    pages: int