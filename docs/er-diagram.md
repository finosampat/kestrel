# KESTREL — Database Entity-Relationship Diagram (34 Tables)

All timestamps are stored as `TIMESTAMPTZ` in UTC. Every market record carries explicit provenance (`source_id` / `is_simulated`) and `market_candles` enforces `UNIQUE (symbol_id, timeframe, timestamp, source_id)` to guarantee zero duplicate candles and zero mixing of simulated and live data.

```mermaid
erDiagram
    users ||--o| user_settings : has
    users ||--o{ watchlists : owns
    users ||--o{ paper_accounts : owns
    users ||--o{ strategies : authors
    users ||--o{ audit_logs : triggers

    watchlists ||--o{ watchlist_symbols : contains
    market_symbols ||--o{ watchlist_symbols : listed_in

    market_data_sources ||--o{ market_data_health : reports
    market_data_sources ||--o{ market_candles : supplies
    market_data_sources ||--o{ market_quotes : supplies

    market_symbols ||--o{ market_candles : has_bars
    market_symbols ||--o{ market_quotes : has_quotes
    market_symbols ||--o{ technical_indicators : has_indicators
    market_symbols ||--o{ detected_patterns : has_detections
    market_symbols ||--o{ trading_signals : has_signals
    market_symbols ||--o{ feature_snapshots : has_features

    candlestick_patterns ||--o{ pattern_rules : defines
    pattern_rules ||--o{ pattern_rule_versions : versions
    pattern_rule_versions ||--o{ detected_patterns : produced_by
    candlestick_patterns ||--o{ detected_patterns : classifies
    detected_patterns ||--o{ trading_signals : triggers

    strategies ||--o{ strategy_versions : versions
    strategy_versions ||--o{ strategy_rule_configurations : configures
    strategy_versions ||--o{ backtest_runs : evaluated_by
    strategies ||--o{ strategy_proposals : proposes

    backtest_runs ||--o{ backtest_trades : executes
    backtest_runs ||--o{ learning_metrics : summarizes
    backtest_runs ||--o{ conditional_performance : segments

    model_registry ||--o{ model_evaluations : evaluated_by

    paper_accounts ||--o{ paper_orders : places
    paper_accounts ||--o{ paper_positions : holds
    paper_accounts ||--o{ simulated_trades : records
    paper_orders ||--o{ simulated_trades : fills

    knowledge_sources ||--o{ ai_analysis_logs : grounds

    users {
        int id PK
        string email UK
        string hashed_password
        string full_name
        string role
        bool is_active
        timestamptz created_at
    }
    user_settings {
        int id PK
        int user_id FK UK
        string default_timeframe
        string theme
        jsonb indicator_preferences
        jsonb alert_preferences
    }
    watchlists {
        int id PK
        int user_id FK
        string name
        bool is_default
        timestamptz created_at
    }
    watchlist_symbols {
        int id PK
        int watchlist_id FK
        int symbol_id FK
        int sort_order
    }
    market_symbols {
        int id PK
        string ticker UK
        string name
        string exchange
        string sector
        string sub_industry
        string asset_class
        bool is_sp500
        bool is_active
    }
    market_data_sources {
        int id PK
        string code UK
        string name
        string provider_type
        bool is_simulated
        bool is_active
        jsonb config_meta
    }
    market_data_health {
        int id PK
        int source_id FK
        string status
        int latency_ms
        timestamptz last_bar_at
        string error_message
        timestamptz checked_at
    }
    market_candles {
        bigint id PK
        int symbol_id FK
        int source_id FK
        string timeframe
        timestamptz timestamp
        numeric open
        numeric high
        numeric low
        numeric close
        bigint volume
        numeric vwap
        bool is_simulated
    }
    market_quotes {
        bigint id PK
        int symbol_id FK
        int source_id FK
        numeric bid
        numeric ask
        numeric last_price
        numeric change_pct
        bigint volume
        bool is_simulated
        timestamptz quoted_at
    }
    candlestick_patterns {
        int id PK
        string slug UK
        string name
        string category
        string direction
        int candle_count
        string description
        bool is_active
    }
    pattern_rules {
        int id PK
        int pattern_id FK
        string name
        bool is_enabled
        int active_version_id
    }
    pattern_rule_versions {
        int id PK
        int rule_id FK
        int version_number
        jsonb parameters
        string checksum
        string notes
        bool is_immutable
        timestamptz created_at
    }
    detected_patterns {
        bigint id PK
        int symbol_id FK
        int pattern_id FK
        int rule_version_id FK
        string timeframe
        timestamptz candle_timestamp
        string direction
        float confidence
        jsonb metrics
        bool is_simulated
        string source_code
    }
    technical_indicators {
        bigint id PK
        int symbol_id FK
        string timeframe
        timestamptz candle_timestamp
        float rsi_14
        float macd_line
        float macd_signal
        float macd_hist
        float volume_sma_20
        float relative_volume
        float vwap
        float ema_9
        float ema_21
        float ema_50
        float ema_200
        float atr_14
        float bb_upper
        float bb_middle
        float bb_lower
        float adx_14
        bool is_simulated
        string source_code
    }
    trading_signals {
        bigint id PK
        int symbol_id FK
        bigint detected_pattern_id FK
        string timeframe
        timestamptz signal_timestamp
        string direction
        string status
        numeric entry_price
        numeric stop_loss
        numeric target_price
        float risk_reward
        float confidence
        jsonb rationale
        bool is_simulated
        string source_code
    }
    strategies {
        int id PK
        int user_id FK
        string slug UK
        string name
        string description
        string status
    }
    strategy_versions {
        int id PK
        int strategy_id FK
        int version_number
        jsonb parameters
        bool is_immutable
    }
    strategy_rule_configurations {
        int id PK
        int strategy_version_id FK
        int pattern_rule_version_id FK
        float weight
        jsonb filter_conditions
    }
    strategy_proposals {
        int id PK
        int strategy_id FK
        string title
        string status
        jsonb proposed_diff
        jsonb evidence_summary
    }
    backtest_runs {
        int id PK
        int strategy_version_id FK
        string split_type
        timestamptz start_at
        timestamptz end_at
        string status
        jsonb summary_metrics
        bool is_simulated
    }
    backtest_trades {
        bigint id PK
        int backtest_run_id FK
        int symbol_id FK
        string direction
        timestamptz entry_at
        timestamptz exit_at
        numeric entry_price
        numeric exit_price
        numeric pnl
        float return_pct
    }
    learning_metrics {
        int id PK
        int backtest_run_id FK
        string metric_name
        float metric_value
        string split_type
    }
    conditional_performance {
        int id PK
        int backtest_run_id FK
        string pattern_slug
        string regime_bucket
        int sample_size
        float win_rate
        float expectancy
        float profit_factor
    }
    model_registry {
        int id PK
        string name
        string version
        string model_type
        string artifact_uri
        string status
    }
    model_evaluations {
        int id PK
        int model_id FK
        string split_type
        jsonb metrics
        timestamptz evaluated_at
    }
    feature_snapshots {
        bigint id PK
        int symbol_id FK
        string timeframe
        timestamptz snapshot_at
        jsonb features
        bool is_simulated
    }
    paper_accounts {
        int id PK
        int user_id FK
        string name
        numeric starting_cash
        numeric cash_balance
        numeric equity
        string currency
    }
    paper_orders {
        bigint id PK
        int account_id FK
        int symbol_id FK
        string side
        string order_type
        numeric quantity
        numeric limit_price
        string status
    }
    paper_positions {
        int id PK
        int account_id FK
        int symbol_id FK
        numeric quantity
        numeric avg_entry_price
        numeric unrealized_pnl
    }
    simulated_trades {
        bigint id PK
        int account_id FK
        bigint order_id FK
        int symbol_id FK
        string side
        numeric quantity
        numeric fill_price
        numeric commission
        timestamptz filled_at
    }
    knowledge_sources {
        int id PK
        string title
        string source_type
        string uri
        jsonb metadata_json
    }
    ai_analysis_logs {
        bigint id PK
        int user_id FK
        int symbol_id FK
        int knowledge_source_id FK
        string prompt_hash
        text response_summary
        string model_name
        timestamptz created_at
    }
    audit_logs {
        bigint id PK
        int user_id FK
        string action
        string entity_type
        string entity_id
        jsonb payload
        timestamptz created_at
    }
```

## Table Inventory (34 Tables)

| Domain | Tables |
|---|---|
| Auth & Settings (2) | `users`, `user_settings` |
| Watchlists & Market Data (7) | `watchlists`, `watchlist_symbols`, `market_symbols`, `market_data_sources`, `market_data_health`, `market_candles`, `market_quotes` |
| Patterns, Indicators & Signals (6) | `candlestick_patterns`, `pattern_rules`, `pattern_rule_versions`, `detected_patterns`, `technical_indicators`, `trading_signals` |
| Strategies (4) | `strategies`, `strategy_versions`, `strategy_rule_configurations`, `strategy_proposals` |
| Backtesting, Learning & ML (7) | `backtest_runs`, `backtest_trades`, `learning_metrics`, `conditional_performance`, `model_registry`, `model_evaluations`, `feature_snapshots` |
| Paper Trading (4) | `paper_accounts`, `paper_orders`, `paper_positions`, `simulated_trades` |
| Knowledge, AI & Governance (3) | `knowledge_sources`, `ai_analysis_logs`, `audit_logs` |
| **Total** | **33 domain tables + `alembic_version` (34 total in schema)** — note all 33 named domain tables from the specification are implemented 1:1. |
