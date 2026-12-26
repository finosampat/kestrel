# KESTREL — System Architecture

> **Brand:** KESTREL by Patbots (`kestrel.patbots.com`) — *"See what others miss"*

## 1. High-Level System Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Web Client (Vercel — kestrel.patbots.com)"]
        UI["React 18 + TypeScript + Vite\nTailwind CSS + shadcn/ui"]
        Charts["TradingView Lightweight Charts\n(Candlesticks, Volume, Overlays, Markers)"]
        State["TanStack Query + TanStack Table\nZustand + Zod"]
        WSClient["WebSocket Market Stream Client"]
        UI --> Charts
        UI --> State
        UI --> WSClient
    end

    subgraph Edge["API Gateway & Application Tier (Render — FastAPI / Python 3.12)"]
        REST["REST API (/api/v1/*)\nAuth, Symbols, Watchlists, Market,\nPatterns, Signals, Strategies, Learning, Paper"]
        WS["WebSocket Hub (/api/v1/ws/market)"]
        Auth["JWT Auth + RBAC\n(demo@kestrel.ai seeded)"]
        RateLimit["Redis Rate Limiter & Provenance Guard"]
    end

    subgraph Engines["Deterministic Quantitative Engines (NO LLM for Pattern Detection)"]
        IndEng["Indicator Engine\nRSI(14), MACD(12/26/9), Vol SMA, RVOL,\nVWAP, EMA(9/21/50/200), ATR(14), BB, ADX"]
        PatEng["27-Pattern Deterministic Detector\nImmutable Rule Versions & Configurable Thresholds"]
        SigEng["Signal Generator\nEntry / Stop / Target / R:R + Provenance"]
        BtEng["Backtesting & Walk-Forward Engine\nChronological Train / Val / OOS Splits (Phase 3+)"]
        LearnEng["Conditional Performance & Proposal Engine\n(Phase 4+)"]
        PaperEng["Paper Trading Execution Engine\n(Phase 6+)"]
    end

    subgraph Providers["Market Data Provider Layer (Never Mix Simulated & Live)"]
        Adapter["MarketDataProvider Protocol\n(Alpaca / Polygon Compatible)"]
        SimProv["Deterministic Simulated Provider\n(is_simulated=true, seeded AAPL/MSFT/NVDA/AMZN/GOOGL/META/TSLA)"]
        LiveProv["Live Provider Adapters\n(Alpaca / Polygon — Opt-in via API Keys)"]
        Adapter --> SimProv
        Adapter --> LiveProv
    end

    subgraph Workers["Async Workers & Scheduler"]
        Worker["Background Worker\n(Ingestion, Indicator/Pattern Scans, Backtests)"]
        Scheduler["Periodic Scheduler\n(Bar Polling, Health Checks, EOD Rolls)"]
    end

    subgraph Storage["Persistence & Caching"]
        PG[("PostgreSQL 16\n34 Tables, UTC Timestamps,\nUnique Candle Constraints, Audit Logs")]
        Redis[("Redis 7\nQuote Cache, Pub/Sub WS Fanout,\nRate Limits, Job Queue")]
    end

    UI -- "HTTPS JSON" --> REST
    WSClient -- "WSS" --> WS
    REST --> Auth
    REST --> RateLimit
    REST --> Engines
    WS <--> Redis
    Engines --> PG
    Providers --> PG
    Worker --> Providers
    Worker --> Engines
    Worker --> Redis
    Scheduler --> Worker
    REST --> Redis
```

## 2. Architectural Principles & Hard Rules

1. **Deterministic Detection Only:** All 27 candlestick pattern detectors and all technical indicators are strictly deterministic mathematical functions over OHLCV arrays. LLMs are never used for pattern detection or price fabrication.
2. **Strict Provenance & Simulation Isolation:** Every candle, quote, indicator, pattern, and signal stores `source_code` and `is_simulated: bool`. Simulated and live data are never mixed in the same series or query result. The UI prominently displays a `SIMULATED DATA` badge whenever `is_simulated=true`.
3. **Chronological Splits (No Look-Ahead Bias):** Backtesting and ML evaluation enforce strict chronological `train / validation / out_of_sample` splits. Historical backtest metrics and ML probabilities are always presented with uncertainty disclaimers — never as guaranteed results.
4. **Immutable Rule Versioning:** Every threshold update to a pattern rule creates a new immutable row in `pattern_rule_versions`. Every `detected_patterns` record references the exact `rule_version_id` that produced it for complete reproducibility.
5. **UTC & Deduplication:** All database timestamps use `TIMESTAMPTZ` in UTC. `market_candles` enforces a unique constraint on `(symbol_id, timeframe, timestamp, source_id)` so duplicate candles cannot be stored.
6. **Monorepo & Deployment Parity:** Follows `finosampat/edgefinder-ai` conventions: `api/` (FastAPI on Render via `render.yaml`), `web/` (Vite/React on Vercel via `web/vercel.json`), and `docs/`.
