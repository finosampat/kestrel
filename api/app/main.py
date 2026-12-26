from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.errors import register_exception_handlers
from app.core.redis_client import cache
from app.services.seed import run_initial_seed


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await cache.connect()
    try:
        async with AsyncSessionLocal() as db:
            await run_initial_seed(db)
    except Exception:
        # Allow app boot even during migration/test overrides
        pass
    yield
    await cache.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description=(
            "KESTREL — AI-Powered Market Intelligence & Paper-Trading Platform "
            "(Patbots · kestrel.patbots.com · See what others miss)"
        ),
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
