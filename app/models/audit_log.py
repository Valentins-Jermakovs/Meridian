from datetime import datetime
from enum import Enum

from sqlmodel import Field, SQLModel


class AuditAction(str, Enum):
    """Actions recorded in the audit log."""

    REGISTER = "register"
    LOGIN = "login"
    FAILED_LOGIN = "failed_login"

    REFRESH = "refresh"

    LOGOUT = "logout"
    LOGOUT_ALL = "logout_all"

    UPDATE_SELF = "update_self"
    ADMIN_UPDATE_USER = "admin_update_user"

    CHANGE_PASSWORD = "change_password"
    CHANGE_ROLE = "change_role"

    ACCOUNT_ACTIVATED = "account_activated"
    ACCOUNT_DEACTIVATED = "account_deactivated"

    TOKEN_REUSE = "token_reuse"
    TOKEN_CLEANUP = "clean_up_tokens"


class AuditLog(SQLModel, table=True):
    """Database model for audit log entries."""

    __tablename__ = "audit_logs"

    id: int | None = Field(
        default=None,
        primary_key=True,
    )

    user_id: int | None = Field(
        default=None,
        foreign_key="users.id",
        index=True,
    )

    action: AuditAction = Field(
        index=True,
    )

    description: str = Field(
        max_length=500,
    )

    success: bool = Field(
        default=True,
        index=True,
    )

    created_at: datetime = Field(
        default_factory=datetime.now,
        index=True,
    )