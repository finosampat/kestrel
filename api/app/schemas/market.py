from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SymbolOut(BaseModel):
    id: int
    ticker: str
    name: str
    exchange: str
    sector: str
    sub_industry: str
    asset_class: str
    is_sp500: bool
    is_seeded: bool = False


class QuoteOut(BaseModel):
    ticker: str
    bid: float
    ask: float
    last_price: float
    prev_close: float
    change_pct: float
    volume: int
    quoted_at: datetime
    source_code: str
    is_simulated: bool


class CandleOut(BaseModel):
    timestamp: datetime
    time: int  # Unix epoch seconds for TradingView Lightweight Charts
    open: float
    high: float
    low: float
    close: float
    volume: int
    vwap: float | None = None


class MarketBarsResponse(BaseModel):
    symbol: str
    timeframe: str
    source_code: str
    is_simulated: bool
    count: int
    bars: list[CandleOut]


class MarketQuotesResponse(BaseModel):
    source_code: str
    is_simulated: bool
    quotes: list[QuoteOut]


class IndicatorPointOut(BaseModel):
    timestamp: datetime
    time: int
    rsi_14: float | None = None
    macd_line: float | None = None
    macd_signal: float | None = None
    macd_hist: float | None = None
    volume_sma_20: float | None = None
    relative_volume: float | None = None
    vwap: float | None = None
    ema_9: float | None = None
    ema_21: float | None = None
    ema_50: float | None = None
    ema_200: float | None = None
    atr_14: float | None = None
    bb_upper: float | None = None
    bb_middle: float | None = None
    bb_lower: float | None = None
    adx_14: float | None = None


class MarketIndicatorsResponse(BaseModel):
    symbol: str
    timeframe: str
    source_code: str
    is_simulated: bool
    latest: IndicatorPointOut | None = None
    series: list[IndicatorPointOut]


class MarketStatusResponse(BaseModel):
    provider_code: str
    provider_name: str
    provider_type: str
    is_simulated: bool
    status: str
    latency_ms: int
    supported_timeframes: list[str]
    seeded_tickers: list[str]
    last_bar_at: datetime | None = None
    error_message: str | None = None


class WatchlistItemOut(BaseModel):
    ticker: str
    name: str
    sector: str
    sort_order: int
    quote: QuoteOut | None = None


class WatchlistOut(BaseModel):
    id: int
    name: str
    is_default: bool
    items: list[WatchlistItemOut]


class WatchlistCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    symbols: list[str] = Field(default_factory=list)


class WatchlistAddSymbolRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=16)
