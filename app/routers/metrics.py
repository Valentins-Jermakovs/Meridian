import asyncio
import logging

import jwt
import psutil

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from routers.dependencies import jwt_manager
from schemas import SystemMetricsResponse


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/metrics",
    tags=["Metrics"],
)


@router.websocket("/ws/stats")
async def metrics_websocket(
    websocket: WebSocket,
    token: str | None = Query(default=None),
) -> None:
    """Stream process metrics to authenticated administrators."""

    if not token:
        await websocket.close(code=1008)
        return

    try:
        payload = jwt_manager.validate_access_token(token)

    except jwt.InvalidTokenError:
        await websocket.close(code=1008)
        return

    roles = payload.get("roles", [])

    if not isinstance(roles, list) or "admin" not in roles:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    logger.info("Administrator connected to metrics WebSocket.")

    process = psutil.Process()
    process.cpu_percent()

    try:
        while True:
            await asyncio.sleep(1)

            memory = process.memory_info()

            data: SystemMetricsResponse = {
                "cpu_percent": process.cpu_percent(),
                "memory_percent": round(
                    process.memory_percent(),
                    2,
                ),
                "memory_used_mb": round(
                    memory.rss / (1024 ** 2)
                ),
            }

            await websocket.send_json(data)

    except WebSocketDisconnect:
        logger.info("Administrator disconnected from metrics WebSocket.")