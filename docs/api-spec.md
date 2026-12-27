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

## 7. Strategies & Walk-Forward Backtesting (Phase 3)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/strategies` | List strategies with immutable `strategy_versions` and linked rule counts |
| `POST` | `/api/v1/strategies/{strategy_id}/versions` | Create a new immutable strategy version |
| `POST` | `/api/v1/backtests` | Execute a deterministic chronological walk-forward backtest (`train / validation / out_of_sample`) with slippage/commission modeling and persist `backtest_runs` + `backtest_trades` |
| `GET` | `/api/v1/backtests` | List historical backtest runs with OOS headline metrics and provenance |
| `GET` | `/api/v1/backtests/{run_id}` | Full backtest run detail including Train/Val/OOS split metrics, equity curve, and non-guarantee disclaimer |
| `GET` | `/api/v1/backtests/{run_id}/trades` | List simulated trades for a run (`?symbol=`, `?direction=`, `?split_type=`) |

## 8. Learning Dashboard & Strategy Proposals (Phase 4)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/learning/heatmap` | Conditional performance matrix (`Pattern x 5 Volatility/Trend Regimes`) + KPI strip (`?run_id=`, `?split_type=out_of_sample\|validation\|train\|all`) |
| `GET` | `/api/v1/learning/hypothetical-trades` | Regime- and R-multiple-enriched hypothetical trades (`?run_id=`, `?split_type=`, `?regime=`, `?pattern_slug=`, `?symbol=`) |
| `GET` | `/api/v1/strategies/proposals` | List human-in-the-loop strategy proposals (`?status=pending_review\|approved\|rejected\|all`) |
| `POST` | `/api/v1/strategies/proposals/generate` | Deterministically synthesize evidence-backed strategy proposals from a completed backtest run |
| `POST` | `/api/v1/strategies/proposals/{proposal_id}/approve` | Approve proposal and create a new immutable `StrategyVersion` applying `proposed_diff` |
| `POST` | `/api/v1/strategies/proposals/{proposal_id}/reject` | Reject proposal with reviewer rationale |

## 9. Calibrated ML Registry & Tool-Grounded AI Analysis (Phase 5)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/models` | List registered calibrated ML models with chronological `train / validation / out_of_sample` ROC-AUC, Brier, ECE, and Accuracy evaluations |
| `POST` | `/api/v1/models/train` | Train and register a walk-forward L2 Logistic + Platt calibrated model on causal `feature_snapshots` |
| `GET` | `/api/v1/models/score` | Score a symbol/timeframe with the latest calibrated model (`?symbol=AAPL&timeframe=1d`) returning calibrated probability and top 5 feature drivers |
| `POST` | `/api/v1/analysis/explain` | Synthesize a tool-grounded technical brief citing deterministic bars, indicators, patterns, signals, ML score, and `knowledge_sources` (logs to `ai_analysis_logs`; narrative only — never detects patterns or fabricates prices) |
| `GET` | `/api/v1/analysis/logs` | List persisted `ai_analysis_logs` (`?symbol=`, `?limit=20`) |

## 10. Paper Trading & Governance Audit Log (Phase 6)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/paper/accounts` | List paper portfolios with mark-to-market equity, cash balance, unrealized P&L, and total return % |
| `POST` | `/api/v1/paper/orders` | Submit a simulated `market` or `limit` (`buy`/`sell`) paper order with slippage & commission modeling |
| `GET` | `/api/v1/paper/orders` | List paper orders (`?account_id=`, `?limit=50`) |
| `GET` | `/api/v1/paper/positions` | List open mark-to-market paper positions (`?account_id=`) |
| `GET` | `/api/v1/paper/trades` | List executed simulated paper trades (`?account_id=`, `?limit=50`) |
| `POST` | `/api/v1/paper/accounts/{account_id}/reset` | Reset paper account to `$100,000.00` virtual cash and record audit event |
| `GET` | `/api/v1/audit/logs` | List governance `audit_logs` (`?limit=50`) |
