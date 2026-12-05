from collections.abc import AsyncGenerator

from sqlmodel import SQLModel, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)

from .config import settings

import models


# Database configuration
DATABASE_URL = (
    f"postgresql+asyncpg://"
    f"{settings.POSTGRES_USER}:"
    f"{settings.POSTGRES_PASSWORD}@"
    f"{settings.POSTGRES_HOST}:"
    f"{settings.POSTGRES_PORT}/"
    f"{settings.POSTGRES_DB}"
)


# Database engine
engine: AsyncEngine = create_async_engine(
    DATABASE_URL,
    echo=False,
)


# Database session
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an asynchronous database session."""

    async with AsyncSession(
        engine,
        expire_on_commit=False,
    ) as session:
        yield session


# Role initialization
async def init_roles(session: AsyncSession):
    """Initialize default database roles."""

    roles = [
        {
            "name": "admin",
            "description": "System administrator",
        },
        {
            "name": "user",
            "description": "Standard user",
        },
    ]

    for role_data in roles:
        result = await session.execute(
            select(models.Role).where(
                models.Role.name == role_data["name"]
            )
        )

        role = result.scalar_one_or_none()

        if role is None:
            session.add(
                models.Role(
                    name=role_data["name"],
                    description=role_data["description"],
                )
            )

    await session.commit()


# Database initialization
async def init_db():
    """Initialize database tables and default roles."""

    async with engine.begin() as connection:
        await connection.run_sync(
            SQLModel.metadata.create_all
        )

    async with AsyncSession(
        engine,
        expire_on_commit=False,
    ) as session:
        await init_roles(session)