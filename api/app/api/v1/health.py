from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis_client import cache
from app.providers.registry import get_active_provider

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    db_ok = True
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    provider = get_active_provider()
    provider_health = await provider.health_check()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": "kestrel-api",
        "timestamp": datetime.now(UTC).isoformat(),
        "database": "connected" if db_ok else "error",
        "redis": "connected" if cache.connected else "memory_fallback",
        "market_data_provider": provider.source_code,
        "is_simulated": provider.is_simulated,
        "provider_status": provider_health.status,
    }
