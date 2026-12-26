"""Active market data provider registry with strict simulated/live isolation."""

from __future__ import annotations

from app.core.config import get_settings
from app.providers.alpaca_polygon import AlpacaMarketDataProvider, PolygonMarketDataProvider
from app.providers.base import MarketDataProvider
from app.providers.simulated import DeterministicSimulatedProvider


def get_active_provider() -> MarketDataProvider:
    settings = get_settings()
    mode = settings.market_data_provider.lower().strip()
    if mode == "alpaca":
        return AlpacaMarketDataProvider(
            api_key=settings.alpaca_api_key,
            api_secret=settings.alpaca_api_secret,
        )
    if mode == "polygon":
        return PolygonMarketDataProvider(api_key=settings.polygon_api_key)
    return DeterministicSimulatedProvider()
