# KESTREL — Phase-by-Phase Backlog (Jira-Ready Epics & Stories)

## Phase 1: Foundation & Live Market Workstation (Implemented)

- **EPIC KES-100: Core Platform, Auth & 34-Table Schema**
  - `KES-101`: Bootstrap FastAPI (Python 3.12), async SQLAlchemy 2, Alembic, Redis 7, PostgreSQL 16, Docker Compose (`api`, `web`, `postgres`, `redis`, `worker`, `scheduler`), `.env.example`, Render (`render.yaml`) & Vercel (`web/vercel.json`) configs.
  - `KES-102`: Create initial Alembic migration covering all 33 domain tables with UTC `TIMESTAMPTZ`, data provenance columns, and `UNIQUE (symbol_id, timeframe, timestamp, source_id)` on `market_candles`.
  - `KES-103`: Implement JWT HS256 auth foundation (`/api/v1/auth/login`, `/api/v1/auth/me`) and idempotent seed for `demo@kestrel.ai`.
- **EPIC KES-110: S&P 500 Universe & Deterministic Market Data Provider**
  - `KES-111`: Add versioned `api/app/data/sp500.csv` seed file and symbol search endpoints (`/api/v1/symbols`, `/api/v1/watchlists`).
  - `KES-112`: Implement `MarketDataProvider` protocol (Alpaca/Polygon-compatible) + deterministic seeded simulator for AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA with strict `is_simulated` isolation.
  - `KES-113`: Implement `/api/v1/market/bars`, `/quotes`, `/status`, and WebSocket `/api/v1/ws/market`.
- **EPIC KES-120: KESTREL Dark-First Dashboard UI**
  - `KES-121`: Build KESTREL brand header (geometric bird logo, wordmark, `SIMULATED DATA` badge, health indicator).
  - `KES-122`: Build three-column workstation: Watchlist sidebar + TradingView Lightweight Charts candlestick/volume chart + timeframe selector (`1m, 5m, 15m, 1h, 4h, 1d, 1w`) + right panel shell.
  - `KES-123`: Add pytest backend tests, Vitest + RTL frontend tests, and GitHub Actions CI (`lint`, `typecheck`, `tests`, `build`).

## Phase 2: Deterministic Indicator Engine, 27 Candlestick Patterns & Signals (Implemented)

- **EPIC KES-200: Technical Indicator Engine**
  - `KES-201`: Implement deterministic indicators: RSI(14), MACD(12/26/9), Volume SMA(20), Relative Volume (RVOL), VWAP, EMA(9, 21, 50, 200), ATR(14), Bollinger Bands(20, 2), ADX(14).
  - `KES-202`: Expose `/api/v1/market/indicators` and persist computed telemetry in `technical_indicators`.
- **EPIC KES-210: 27 Deterministic Candlestick Pattern Detectors & Immutable Rule Versions**
  - `KES-211`: Implement all 27 detectors (single-, two-, three-, and five-candle patterns) with configurable threshold parameters and zero LLM usage.
  - `KES-212`: Implement immutable `pattern_rule_versions` storage, checksum hashing, and `/api/v1/patterns`, `/api/v1/patterns/rules`, `/api/v1/patterns/rules/{rule_id}/versions`, `/api/v1/patterns/detections`, `/api/v1/patterns/scan`.
  - `KES-213`: Unit test every single one of the 27 patterns with positive & negative synthetic candle fixtures.
- **EPIC KES-220: Signal Generation & Chart Integration**
  - `KES-221`: Generate deterministic `trading_signals` with ATR-anchored entry, stop-loss, target, risk-reward ratio, and structured rationale.
  - `KES-222`: Render bullish markers below candles (`#16C784`) and bearish markers above candles (`#EA3943`), indicator overlays/telemetry strip, pattern filter controls, detection history, and interactive Rules tab.

## Phase 3: Walk-Forward Backtesting Engine (Implemented)

- **EPIC KES-300: Chronological Backtesting**
  - `KES-301`: Implement deterministic event-driven backtester with strict chronological `train / validation / out_of_sample` splits, next-bar open execution, slippage, and commission modeling.
  - `KES-302`: Persist `backtest_runs` and `backtest_trades` with full strategy version & rule version provenance, `/api/v1/strategies` + `/api/v1/backtests` endpoints, and Backtesting UI with equity curve & trade ledger.

## Phase 4: Learning Dashboard (`/learning`) & Strategy Proposals (Implemented)

- **EPIC KES-400: Conditional Performance & Proposal Workflow**
  - `KES-401`: Compute `conditional_performance` buckets (pattern x 5 volatility/trend regimes) and `learning_metrics` across chronological splits.
  - `KES-402`: Build `/learning` page with conditional performance heatmap, TanStack hypothetical trade table, and human-in-the-loop `strategy_proposals` approval queue creating immutable `StrategyVersion`s.

## Phase 5: ML Ranking & Grounded AI Analysis Layer (Implemented)

- **EPIC KES-500: Calibrated ML Scorer & Tool-Grounded Narrative**
  - `KES-501`: Train calibrated tabular classifiers on `feature_snapshots` with walk-forward OOS evaluation logged in `model_registry` / `model_evaluations`.
  - `KES-502`: Add grounded explanation assistant (`ai_analysis_logs`, `knowledge_sources`) strictly for narrative synthesis — never pattern detection or price fabrication.

## Phase 6: Paper Trading & Production Hardening (Implemented)

- **EPIC KES-600: Paper Execution & Live Provider Cutover**
  - `KES-601`: Implement paper accounts, order simulation, position mark-to-market, and trade ledger (`paper_accounts`, `paper_orders`, `paper_positions`, `simulated_trades`).
  - `KES-602`: Wire live Alpaca/Polygon credentials, rate-limit budgets, observability, and audit logging (`audit_logs`).
