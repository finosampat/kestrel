# KESTREL — API Contract (`/api/v1`)

All endpoints return JSON with UTC ISO-8601 timestamps. Every market, indicator, pattern, and signal payload includes explicit provenance metadata (`is_simulated`, `source_code`).

## 1. Health & Auth

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Service health (DB, Redis, active data source, `is_simulated` flag) |
| `POST` | `/api/v1/auth/login` | Authenticate with email/password (seeded demo: `demo@kestrel.ai` / `kestrel-demo-2026`), returns JWT access & refresh tokens |
| `GET` | `/api/v1/auth/me` | Return current authenticated user profile & `user_settings` |

## 2. Symbols & Watchlists

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/symbols` | List/search S&P 500 universe (`?q=`, `?sector=`, `?seeded_only=`, `?limit=`, `?offset=`) |
| `GET` | `/api/v1/symbols/{ticker}` | Detailed metadata + latest quote for a single ticker |
| `GET` | `/api/v1/watchlists` | List watchlists for current user (or default seeded watchlist in demo mode) with latest quotes |
| `POST` | `/api/v1/watchlists` | Create a new watchlist |
| `POST` | `/api/v1/watchlists/{watchlist_id}/symbols` | Add a symbol ticker to a watchlist |
| `DELETE` | `/api/v1/watchlists/{watchlist_id}/symbols/{ticker}` | Remove a symbol ticker from a watchlist |

## 3. Market Data

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/market/bars` | Fetch OHLCV bars (`?symbol=AAPL&timeframe=1d&limit=200`). Never mixes simulated & live sources. |
| `GET` | `/api/v1/market/quotes` | Fetch latest quotes (`?symbols=AAPL,MSFT,NVDA`) with `is_simulated` and `source_code` |
| `GET` | `/api/v1/market/indicators` | Compute/fetch deterministic indicators (`?symbol=AAPL&timeframe=1d&limit=200`) — RSI(14), MACD(12/26/9), Vol SMA(20), RVOL, VWAP, EMA(9/21/50/200), ATR(14), BB(20,2), ADX(14) |
| `GET` | `/api/v1/market/status` | Active market data source status, health checks, simulated mode flag, last bar timestamps |

## 4. Candlestick Patterns & Rules (Deterministic Only)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/patterns` | List all 27 candlestick pattern definitions with active rule & version metadata |
| `GET` | `/api/v1/patterns/rules` | List pattern rules and their immutable `pattern_rule_versions` |
| `POST` | `/api/v1/patterns/rules/{rule_id}/versions` | Create a new immutable rule version with updated thresholds and activate it |
| `GET` | `/api/v1/patterns/detections` | Query detected patterns (`?symbol=AAPL&timeframe=1d&direction=bullish&pattern_slug=hammer&limit=100`) |
| `POST` | `/api/v1/patterns/scan` | Run deterministic 27-pattern scan + signal generation on `?symbol=AAPL&timeframe=1d` and persist detections |

## 5. Trading Signals

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/signals` | List deterministic trading signals (`?symbol=AAPL&timeframe=1d&direction=bullish&status=active&limit=50`) with entry, stop-loss, target, R:R, confidence, and rationale |
| `GET` | `/api/v1/signals/{signal_id}` | Detailed breakdown of a single trading signal |

## 6. WebSocket Stream

| Protocol | Path | Description |
|---|---|---|
| `WS` | `/api/v1/ws/market` | Subscribe to real-time/simulated quote & bar updates (`{"action": "subscribe", "symbols": ["AAPL", "NVDA"], "timeframe": "1d"}`). Emits JSON frames tagged with `is_simulated` and `source_code`. |

## 7. Planned Endpoints (Phases 3–6)

- **Phase 3 (Backtesting):** `POST /api/v1/backtests`, `GET /api/v1/backtests/{id}`, `GET /api/v1/backtests/{id}/trades`
- **Phase 4 (Learning Dashboard):** `GET /api/v1/learning/heatmap`, `GET /api/v1/learning/hypothetical-trades`, `GET /api/v1/strategies/proposals`, `POST /api/v1/strategies/proposals/{id}/approve`
- **Phase 5 (ML/LLM):** `GET /api/v1/models`, `POST /api/v1/analysis/explain` (grounded narrative only — never pattern detection)
- **Phase 6 (Paper Trading):** `GET /api/v1/paper/accounts`, `POST /api/v1/paper/orders`, `GET /api/v1/paper/positions`
