# KESTREL — Frontend & Backend Project Structure

```text
kestrel/
├── .env.example                          # Local development environment template
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml                        # Lint (ruff), typecheck (tsc), pytest, vitest, Vite build
├── docker-compose.yml                    # frontend, backend, postgres, redis, worker, scheduler
├── render.yaml                           # Render Blueprint (API web service, Postgres 16, Redis 7)
├── README.md                             # Developer onboarding & quickstart
├── docs/
│   ├── architecture.md                   # System architecture diagram & hard rules
│   ├── project-structure.md              # This file
│   ├── er-diagram.md                     # Full 34-table Mermaid ERD + constraints
│   ├── api-spec.md                       # /api/v1 REST & WebSocket contract
│   ├── market-data-provider.md           # Provider protocol, Alpaca/Polygon adapter, deterministic simulator
│   ├── wireframes.md                     # Main dashboard & /learning dashboard wireframes
│   ├── roadmap.md                        # Phase-by-phase Jira-ready epics & stories
│   ├── risks-and-dependencies.md         # Technical risks, mitigations, external dependencies
│   └── deployment.md                     # Render + Vercel + GoDaddy DNS deployment guide
├── api/
│   ├── Dockerfile
│   ├── pyproject.toml                    # Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, pytest, ruff
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       └── 20261226_0001_initial_schema.py   # All 34 tables + indexes + unique constraints
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                       # FastAPI factory, lifespan, CORS, router mount
│   │   ├── core/
│   │   │   ├── config.py                 # Pydantic Settings (DB, Redis, JWT, Provider mode)
│   │   │   ├── database.py               # Async SQLAlchemy 2 engine & session dependency
│   │   │   ├── redis_client.py           # Async Redis cache + pub/sub + graceful fallback
│   │   │   ├── security.py               # JWT HS256, bcrypt, get_current_user / optional
│   │   │   └── errors.py                 # Structured JSON exception handlers
│   │   ├── data/
│   │   │   └── sp500.csv                 # Versioned static S&P 500 universe seed file
│   │   ├── models/                       # SQLAlchemy 2 ORM models (all 34 tables)
│   │   │   ├── __init__.py
│   │   │   ├── base.py                   # DeclarativeBase + TimestampMixin
│   │   │   ├── auth.py                   # users, user_settings
│   │   │   ├── market.py                 # market_symbols, watchlists, watchlist_symbols,
│   │   │   │                             # market_data_sources, market_data_health,
│   │   │   │                             # market_candles, market_quotes
│   │   │   ├── patterns.py               # candlestick_patterns, pattern_rules,
│   │   │   │                             # pattern_rule_versions, detected_patterns,
│   │   │   │                             # technical_indicators, trading_signals
│   │   │   ├── strategies.py             # strategies, strategy_versions,
│   │   │   │                             # strategy_rule_configurations, strategy_proposals
│   │   │   ├── learning.py               # backtest_runs, backtest_trades, learning_metrics,
│   │   │   │                             # conditional_performance, model_registry,
│   │   │   │                             # model_evaluations, feature_snapshots
│   │   │   ├── paper.py                  # paper_accounts, paper_orders, paper_positions,
│   │   │   │                             # simulated_trades
│   │   │   └── governance.py             # knowledge_sources, ai_analysis_logs, audit_logs
│   │   ├── schemas/                      # Pydantic v2 request/response schemas
│   │   │   ├── auth.py
│   │   │   ├── market.py
│   │   │   ├── patterns.py
│   │   │   └── signals.py
│   │   ├── providers/                    # Market data provider abstraction
│   │   │   ├── base.py                   # MarketDataProvider Protocol & DTOs
│   │   │   ├── simulated.py              # Deterministic seeded simulator (7 core tickers)
│   │   │   ├── alpaca_polygon.py         # Alpaca / Polygon compatible live adapter interface
│   │   │   └── registry.py               # Provider selection & isolation guard
│   │   ├── engines/                      # Deterministic quantitative engines
│   │   │   ├── indicators.py             # RSI(14), MACD, Vol SMA, RVOL, VWAP, EMAs, ATR, BB, ADX
│   │   │   ├── patterns.py               # All 27 deterministic candlestick pattern detectors
│   │   │   └── signals.py                # Deterministic signal generation (entry/stop/target/R:R)
│   │   ├── services/
│   │   │   ├── seed.py                   # Idempotent DB seeding (demo user, S&P 500, 27 patterns, bars)
│   │   │   └── market_service.py         # Candle/quote queries, indicator/pattern scans, WS feed
│   │   ├── workers/
│   │   │   ├── worker.py                 # Background scan & ingestion worker entrypoint
│   │   │   └── scheduler.py              # Periodic bar & health-check scheduler entrypoint
│   │   └── api/
│   │       └── v1/
│   │           ├── router.py             # Aggregates all /api/v1 routers
│   │           ├── health.py             # GET /api/v1/health
│   │           ├── auth.py               # /api/v1/auth/*
│   │           ├── symbols.py            # /api/v1/symbols/*
│   │           ├── watchlists.py         # /api/v1/watchlists/*
│   │           ├── market.py             # /api/v1/market/* (bars, quotes, indicators, status)
│   │           ├── patterns.py           # /api/v1/patterns/* (catalog, rules, detections)
│   │           ├── signals.py            # /api/v1/signals/*
│   │           └── ws.py                 # WS /api/v1/ws/market
│   └── tests/
│       ├── conftest.py                   # Async SQLite/Postgres test fixtures & TestClient
│       ├── unit/
│       │   ├── test_simulated_provider.py
│       │   ├── test_indicators.py
│       │   ├── test_patterns_27.py
│       │   └── test_signals.py
│       └── integration/
│           └── test_api_v1.py
└── web/
    ├── Dockerfile
    ├── vercel.json                       # Vercel SPA rewrites & Vite build config
    ├── package.json                      # React 18, TS, Vite, Tailwind, Lightweight Charts, TanStack, Zustand, Zod, Vitest
    ├── tsconfig.json
    ├── vite.config.ts
    ├── vitest.config.ts
    ├── tailwind.config.js
    ├── postcss.config.js
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── index.css                     # Deep navy #0B1220 theme tokens & scrollbar styles
        ├── types/
        │   └── market.ts                 # Zod schemas & inferred TypeScript types
        ├── lib/
        │   ├── api.ts                    # Typed fetch client for /api/v1 + auth token header
        │   └── utils.ts                  # cn(), number/currency/percent formatters
        ├── store/
        │   └── useDashboardStore.ts      # Zustand store (selected symbol, timeframe, filters, overlays)
        ├── hooks/
        │   └── useMarketSocket.ts        # Reconnecting WebSocket hook for live/simulated ticks
        ├── components/
        │   ├── ui/                       # shadcn/ui primitives (badge, button, card, input, tabs)
        │   ├── layout/
        │   │   ├── KestrelLogo.tsx       # Minimalist geometric bird symbol + KESTREL wordmark
        │   │   └── TopBar.tsx            # Brand bar, SIMULATED DATA badge, health status, auth menu
        │   ├── chart/
        │   │   └── CandlestickChart.tsx  # TradingView Lightweight Charts (candles, volume, EMAs, BB, markers)
        │   └── dashboard/
        │       ├── WatchlistSidebar.tsx  # Left column: watchlist, symbol search, pattern filters, timeframes
        │       ├── IndicatorStrip.tsx    # Compact RSI, MACD, RVOL, VWAP, ATR, ADX telemetry strip
        │       └── RightAnalysisPanel.tsx# Right column: Signals | Analysis | Rules tabs
        ├── pages/
        │   └── DashboardPage.tsx         # Three-column main workstation
        └── __tests__/
            └── Dashboard.test.tsx        # Vitest + React Testing Library suite
```
