"""Periodic scheduler for bar refresh and market data health telemetry."""

from __future__ import annotations

import asyncio
import logging

from app.core.database import AsyncSessionLocal
from app.models.market import MarketDataHealth
from app.providers.registry import get_active_provider
from app.services.market_service import get_or_create_active_source

logging.basicConfig(level=logging.INFO, format="%(asctime)s [scheduler] %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


async def run_scheduler() -> None:
    logger.info("KESTREL scheduler started")
    while True:
        try:
            provider = get_active_provider()
            health = await provider.health_check()
            async with AsyncSessionLocal() as db:
                source = await get_or_create_active_source(db)
                db.add(
                    MarketDataHealth(
                        source_id=source.id,
                        status=health.status,
                        latency_ms=health.latency_ms,
                        error_message=health.error_message,
                    )
                )
                await db.commit()
            logger.info("Health check recorded: %s (%s)", health.source_code, health.status)
        except Exception as exc:
            logger.warning("Scheduler tick error: %s", exc)
        await asyncio.sleep(300)


if __name__ == "__main__":
    asyncio.run(run_scheduler())
