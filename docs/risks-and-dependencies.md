# KESTREL — Technical Risks & External Dependencies

## 1. Technical Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| **Mixing simulated and live market data** | Corrupted charts, invalid signals, user trust loss | Medium | Enforce `source_id` + `is_simulated` filtering on all queries, unique constraint `(symbol_id, timeframe, timestamp, source_id)`, and prominent `SIMULATED DATA` UI badge. |
| **Look-ahead bias in backtesting / ML** | Inflated backtest metrics that fail out-of-sample | High | Enforce strict chronological `train / validation / out_of_sample` splits; compute indicators and patterns strictly from bars `<= t`; always display non-guarantee disclaimers. |
| **Ambiguous candlestick pattern definitions** | Non-reproducible detections when thresholds change | Medium | Pure deterministic math (zero LLM), configurable thresholds persisted in immutable `pattern_rule_versions` with SHA-256 checksums, and unit tests for all 27 patterns. |
| **Live market API rate limits & outages** | Missing bars or WebSocket disconnects | Medium | Redis caching, exponential backoff, `market_data_health` telemetry, and fail-closed behavior (never silently fabricating live prices). |
| **High-volume intraday candle storage growth** | Slow queries on `1m` / `5m` bars | Medium | Composite index on `(symbol_id, timeframe, timestamp DESC)`, bounded default query limits, and future TimescaleDB/partitioning path on `market_candles`. |
| **Chart rendering performance with overlays & markers** | UI jank on large bar series | Low | TradingView Lightweight Charts (Canvas-based) with memoized series updates and capped marker payloads. |

## 2. External Dependencies

| Dependency | Purpose | Required in Phase 1–2? | Notes |
|---|---|---|---|
| **PostgreSQL 16** | Primary relational store (33 domain tables) | Yes (Docker Compose / Render) | Tests also support async SQLite (`aiosqlite`) for fast isolated CI unit runs alongside Postgres migration checks. |
| **Redis 7** | Quote cache, WS pub/sub, rate limiting | Optional (graceful in-memory fallback) | Required for multi-worker production fanout on Render. |
| **Alpaca Data API v2 / Polygon.io** | Live US equities OHLCV & quotes | No (Phase 6 opt-in) | Adapter interface implemented in Phase 1; deterministic simulated provider powers Phases 1–2 out of the box. |
| **TradingView Lightweight Charts** | Interactive financial candlestick & volume charting | Yes | Apache-2.0 licensed, Canvas-accelerated. |
| **Render + Vercel + GoDaddy DNS** | Production hosting (`kestrel.patbots.com`) | Deployment only | Matches `finosampat/edgefinder-ai` topology (`render.yaml` + `web/vercel.json`). |
