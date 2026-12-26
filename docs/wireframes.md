# KESTREL — Dashboard Wireframes

> **Palette:** Deep Navy `#0B1220` (canvas), Slate Navy `#111A2E` (panels), Border `#1E2B45`, Electric Teal `#00D4AA` (primary accent), Steel Silver `#AAB7C4` (secondary text), Bullish `#16C784`, Bearish `#EA3943`, Amber `#F0B44D` (warnings / `SIMULATED DATA` badge). Green/red reserved strictly for bullish/bearish market semantics.

## 1. Main Dashboard Wireframe (`/`)

Three-column workstation optimized for 1440px+ desktop with responsive stacking on narrower viewports.

```text
+----------------------------------------------------------------------------------------------------------+
| [/\ KESTREL]  See what others miss     | [SIMULATED DATA] | Feed: OK (12ms) | [Dashboard] [/learning]   |
|                                        | Search S&P 500...|                  | demo@kestrel.ai [Logout] |
+----------------------+----------------------------------------------------+------------------------------+
| LEFT COLUMN (260px)  | CENTER COLUMN (Fluid)                              | RIGHT COLUMN (340px)         |
|                      |                                                    |                              |
| [Watchlist: Core 7]  | AAPL  Apple Inc.  $228.45  +1.24%   [SIMULATED]    | [Signals] [Analysis] [Rules] |
| +------------------+ | Timeframes: [1m][5m][15m][1h][4h][*1d*][1w]        | ---------------------------- |
| | AAPL  228.45 +1.2%| | Overlays: [x]EMA9 [x]EMA21 [ ]EMA50 [ ]EMA200 [ ]BB| Active Signals (3)           |
| | MSFT  424.10 -0.4%| |                                                    | +--------------------------+ |
| | NVDA  136.80 +2.8%| | +------------------------------------------------+ | | BULLISH  Bullish Engulf. | |
| | AMZN  208.15 +0.6%| | |   Candlestick Chart (Lightweight Charts)       | | | Entry:  $228.40          | |
| | GOOGL 178.90 -0.2%| | |     ^ Bullish markers below candles (#16C784)  | | | Stop:   $224.10 (-1.9%)  | |
| | META  585.30 +1.1%| | |     v Bearish markers above candles (#EA3943)  | | | Target: $237.00 (+3.8%)  | |
| | TSLA  342.60 -1.5%| | |     EMA 9/21/50/200 & Bollinger overlays       | | | R:R 2.00 | Conf: 78%     | |
| +------------------+ | |     Interactive zoom, pan, crosshair OHLCV     | | +--------------------------+ |
| [+ Add S&P 500 ...]  | +------------------------------------------------+ |                              |
|                      | |   Volume Histogram Pane                        | | Detection History (Recent)   |
| PATTERN FILTERS      | +------------------------------------------------+ | - 2026-12-22 Hammer (Bull)   |
| Direction:           |                                                    | - 2026-12-18 Doji (Neutral)  |
| [All][Bull][Bear]    | INDICATOR TELEMETRY STRIP                          | - 2026-12-12 Shooting Star   |
|                      | RSI(14): 58.4 | MACD: +1.12 | RVOL: 1.34x          |                              |
| Pattern Search:      | VWAP: $227.90 | ATR(14): 3.42 | ADX(14): 24.8      | (Analysis tab: indicator     |
| [Filter 27 patterns] |                                                    |  breakdown + regime summary; |
| [x] Hammer           | Disclaimer: Deterministic pattern & indicator      |  Rules tab: 27 patterns,     |
| [x] Bullish Engulf.  | output on simulated data. Not financial advice.    |  immutable version viewer &  |
| [x] Morning Star ... |                                                    |  threshold editor)           |
+----------------------+----------------------------------------------------+------------------------------+
```

## 2. Learning Dashboard Wireframe (`/learning` — Planned Phase 4)

Dedicated research & evaluation view strictly separating chronological `Train`, `Validation`, and `Out-of-Sample (OOS)` splits.

```text
+----------------------------------------------------------------------------------------------------------+
| [/\ KESTREL]  Learning & Strategy Evaluation   | Split: [Train] [Validation] [*Out-of-Sample*]           |
| Notice: Historical/simulated backtest metrics are not guaranteed future results.                         |
+----------------------------------------------------------------------------------------------------------+
| KPI STRIP:  OOS Win Rate: 54.2%  |  Expectancy: +0.31R  |  Profit Factor: 1.48  |  Sample Size: 412      |
+----------------------------------------------------------------------------------------------------------+
| CONDITIONAL PERFORMANCE HEATMAP (Pattern x Volatility/Trend Regime)                                      |
|                     | Low Vol / Up | Low Vol / Down | High Vol / Up | High Vol / Down | Sideways         |
| Bullish Engulfing   | +0.48R (n=42)|  -0.12R (n=19) | +0.62R (n=31) |  -0.25R (n=22)  | +0.11R (n=28)    |
| Hammer              | +0.39R (n=38)|  +0.18R (n=27) | +0.44R (n=24) |  +0.05R (n=18)  | +0.02R (n=35)    |
| Morning Star        | +0.55R (n=16)|  +0.21R (n=14) | +0.71R (n=12) |  -0.08R (n=11)  | +0.09R (n=15)    |
| Shooting Star       | -0.19R (n=29)|  +0.42R (n=25) | -0.05R (n=20) |  +0.58R (n=26)  | +0.14R (n=31)    |
+------------------------------------------------------------+---------------------------------------------+
| HYPOTHETICAL TRADE TABLE (TanStack Table, filterable)      | STRATEGY PROPOSAL QUEUE                     |
| Date       | Sym  | Pattern       | Regime   | Entry | R   | +-----------------------------------------+ |
| 2026-11-18 | NVDA | Morning Star  | HiVol/Up | 131.2 | +2.1| | PROP-014: Tighten Hammer Lower Wick >=2.2| |
| 2026-11-15 | AAPL | Hammer        | LoVol/Up | 221.4 | +1.4| | Evidence: OOS Expectancy +0.14R (n=84)   | |
| 2026-11-12 | TSLA | Shooting Star | HiVol/Dn | 356.0 | -1.0| | Status: PENDING REVIEW                   | |
| 2026-11-09 | MSFT | Bull Engulf   | LoVol/Up | 418.5 | +1.8| | [Inspect Diff] [Approve] [Reject]        | |
|                                                            | +-----------------------------------------+ |
+------------------------------------------------------------+---------------------------------------------+
```
