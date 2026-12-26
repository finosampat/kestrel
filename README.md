# KESTREL — AI-Powered Market Intelligence & Paper-Trading Platform

> **Patbots** · `kestrel.patbots.com` · *"See what others miss"*

KESTREL is a deterministic-first market intelligence, candlestick pattern detection, technical indicator telemetry, and paper-trading platform built on Python 3.12 / FastAPI and React 18 / TypeScript / TradingView Lightweight Charts.

## Key Capabilities (Phases 1 & 2)

- **Three-Column Dark-First Workstation:** Deep navy (`#0B1220`) & electric teal (`#00D4AA`) interface with watchlist sidebar, interactive candlestick + volume chart, indicator overlays, and Signals / Analysis / Rules tabs.
- **Deterministic Simulated Market Data Provider:** Seeded for `AAPL`, `MSFT`, `NVDA`, `AMZN`, `GOOGL`, `META`, `TSLA` (plus S&P 500 universe from `api/app/data/sp500.csv`). Every simulated record is explicitly flagged (`is_simulated: true`) and never mixed with live data.
- **Technical Indicator Engine:** RSI(14), MACD(12/26/9), Volume SMA(20), Relative Volume (RVOL), VWAP, EMA(9/21/50/200), ATR(14), Bollinger Bands(20, 2), and ADX(14).
- **27 Deterministic Candlestick Pattern Detectors:** Strictly rule-based (no LLM pattern detection) with configurable thresholds, immutable `pattern_rule_versions`, bullish/bearish chart markers, and ATR-anchored trading signals (`entry`, `stop_loss`, `target_price`, `risk_reward`).
- **Real-Time Updates:** WebSocket endpoint (`/api/v1/ws/market`) streaming quote updates with provenance metadata.

## Quick Start

```bash
cp .env.example .env
docker compose up --build
```

Demo login credentials (auto-seeded on startup):
- **Email:** `demo@kestrel.ai`
- **Password:** `kestrel-demo-2026`

## Documentation

- [System Architecture](docs/architecture.md)
- [Project Structure](docs/project-structure.md)
- [Database ER Diagram (33 Domain Tables)](docs/er-diagram.md)
- [API Specification (`/api/v1`)](docs/api-spec.md)
- [Market Data Provider Design](docs/market-data-provider.md)
- [Dashboard & Learning Wireframes](docs/wireframes.md)
- [Phase-by-Phase Roadmap](docs/roadmap.md)
- [Technical Risks & Dependencies](docs/risks-and-dependencies.md)
- [Deployment Guide](docs/deployment.md)

## Running Tests

```bash
# Backend
cd api && pytest -q

# Frontend
cd web && npm run typecheck && npm test && npm run build
```

> **Disclaimer:** Pattern detections, technical indicators, signals, and simulated market data are for research and educational purposes only and are never guaranteed results or financial advice.
