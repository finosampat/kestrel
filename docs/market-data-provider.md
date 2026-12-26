# KESTREL — Market Data Provider Design

## 1. Core Principles

1. **Provider-Agnostic Protocol:** All market data adapters implement the `MarketDataProvider` Python `Protocol` (matching `finosampat/edgefinder-ai/api/app/providers/base.py`).
2. **Alpaca & Polygon Compatibility:** DTOs (`CandleDTO`, `QuoteDTO`, `ProviderHealthDTO`) map 1:1 to Alpaca Data API v2 (`/v2/stocks/{symbol}/bars`, `/v2/stocks/quotes/latest`) and Polygon.io (`/v2/aggs/ticker/{ticker}/range/...`, `/v2/last/trade/{ticker}`).
3. **Strict Isolation (Never Mix Simulated & Live):**
   - Each provider has a unique `source_code` (`simulated_deterministic`, `alpaca_live`, `polygon_live`) and immutable `is_simulated: bool`.
   - Active provider selection is controlled by configuration (`MARKET_DATA_PROVIDER=simulated|alpaca|polygon`).
   - Database queries always filter by the active `source_id` / `is_simulated` flag — simulated candles are never stitched onto live candles.
   - Live providers require valid API keys and fail loudly (never silently fabricating prices) if credentials are missing or upstream returns errors.

## 2. Provider Interface

```python
class MarketDataProvider(Protocol):
    source_code: str
    source_name: str
    provider_type: str  # "simulated" | "alpaca" | "polygon"
    is_simulated: bool

    async def fetch_bars(
        self,
        symbol: str,
        timeframe: str,   # "1m" | "5m" | "15m" | "1h" | "4h" | "1d" | "1w"
        limit: int = 200,
    ) -> list[CandleDTO]: ...

    async def fetch_quote(self, symbol: str) -> QuoteDTO: ...

    async def health_check(self) -> ProviderHealthDTO: ...
```

## 3. Deterministic Simulated Provider (`simulated_deterministic`)

- **Seeded Core Tickers:** `AAPL`, `MSFT`, `NVDA`, `AMZN`, `GOOGL`, `META`, `TSLA` (plus deterministic generation on demand for any S&P 500 ticker in `sp500.csv`).
- **Deterministic PRNG:** Uses `hashlib.sha256(f"{ticker}:{timeframe}:kestrel-v1")` to seed a local `random.Random` generator so identical inputs always produce identical OHLCV sequences across restarts, environments, and CI test runs.
- **Realistic Market Microstructure & Pattern Variety:**
  - Base prices anchored to realistic reference levels per ticker (`AAPL ~ 228`, `MSFT ~ 424`, `NVDA ~ 136`, `AMZN ~ 208`, `GOOGL ~ 178`, `META ~ 585`, `TSLA ~ 342`).
  - Regime-switching drift + volatility clusters + realistic volume surges so indicators (RSI, MACD, Bollinger Bands, ADX, RVOL, VWAP) and candlestick patterns occur naturally and reproducibly.
  - Strictly valid OHLC invariants: `low <= min(open, close) <= max(open, close) <= high`, `volume > 0`, UTC timestamps aligned to timeframe boundaries, zero duplicate timestamps.
- **Explicit Flagging:** Every returned `CandleDTO`, `QuoteDTO`, DB row, API response, and WebSocket message carries `is_simulated=True` and `source_code="simulated_deterministic"`. The frontend displays an amber `SIMULATED DATA` badge in the top bar and chart header whenever `is_simulated` is true.

## 4. Alpaca / Polygon Live Adapters (Opt-In)

- `AlpacaMarketDataProvider`: Uses `ALPACA_API_KEY` + `ALPACA_API_SECRET` against `https://data.alpaca.markets/v2`. Maps KESTREL timeframes (`1m` -> `1Min`, `5m` -> `5Min`, `15m` -> `15Min`, `1h` -> `1Hour`, `4h` -> `4Hour`, `1d` -> `1Day`, `1w` -> `1Week`).
- `PolygonMarketDataProvider`: Uses `POLYGON_API_KEY` against `https://api.polygon.io/v2`. Maps KESTREL timeframes to Polygon `(multiplier, timespan)` pairs.
- **Fail-Closed Rule:** If `MARKET_DATA_PROVIDER` is set to `alpaca` or `polygon` without valid API credentials, the provider raises `ProviderConfigurationError` and reports `status="degraded"` in `/api/v1/market/status` rather than fabricating live prices.
