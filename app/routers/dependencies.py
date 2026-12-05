from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.config import settings
from config.database import get_session

from facades import (
    AuditLogFacade,
    AuthFacade,
    UserFacade,
)

from utils import JWTAuth, JWTManager


jwt_manager = JWTManager(
    secret_key=settings.JWT_SECRET_KEY,
    algorithm=settings.JWT_ALGORITHM,
    access_token_expire_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
)

jwt_auth = JWTAuth(
    jwt_manager=jwt_manager,
)


def get_auth_facade(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthFacade:
    """Provide the authentication facade."""

    return AuthFacade(
        session=session,
        jwt_manager=jwt_manager,
    )


def get_user_facade(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserFacade:
    """Provide the user facade."""

    return UserFacade(
        session=session,
    )


def get_audit_log_facade(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuditLogFacade:
    """Provide the audit log facade."""

    return AuditLogFacade(
        session=session,
    )