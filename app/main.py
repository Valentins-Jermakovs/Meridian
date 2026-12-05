from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from config.database import engine, init_db
from config.redis import close_redis, init_redis

from routers import main_router


async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize and release application resources."""

    try:
        await init_db()
        await init_redis()

        yield

    finally:
        try:
            await close_redis()
        finally:
            await engine.dispose()


app = FastAPI(
    title="Meridian",
    lifespan=lifespan,
)

app.include_router(main_router)