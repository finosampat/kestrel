"""Background worker for market data ingestion and deterministic pattern scans."""

from __future__ import annotations

import asyncio
import logging

from app.core.database import AsyncSessionLocal
from app.core.redis_client import cache
from app.services.seed import run_initial_seed

logging.basicConfig(level=logging.INFO, format="%(asctime)s [worker] %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


async def run_worker() -> None:
    await cache.connect()
    logger.info("KESTREL worker started (redis_connected=%s)", cache.connected)
    try:
        async with AsyncSessionLocal() as db:
            await run_initial_seed(db)
        while True:
            await asyncio.sleep(60)
    finally:
        await cache.close()


if __name__ == "__main__":
    asyncio.run(run_worker())
