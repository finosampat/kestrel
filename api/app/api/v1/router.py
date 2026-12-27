from fastapi import APIRouter

from app.api.v1 import (
    auth,
    backtests,
    health,
    learning,
    market,
    models_ai,
    paper,
    patterns,
    signals,
    symbols,
    watchlists,
    ws,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(symbols.router)
api_router.include_router(watchlists.router)
api_router.include_router(market.router)
api_router.include_router(patterns.router)
api_router.include_router(signals.router)
api_router.include_router(backtests.router)
api_router.include_router(learning.router)
api_router.include_router(models_ai.router)
api_router.include_router(paper.router)
api_router.include_router(ws.router)
