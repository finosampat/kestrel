import pytest


@pytest.mark.asyncio
async def test_health_and_market_status(client):
    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["is_simulated"] is True

    s = await client.get("/api/v1/market/status")
    assert s.status_code == 200
    status_data = s.json()
    assert status_data["is_simulated"] is True
    assert status_data["provider_code"] == "simulated_deterministic"
    assert set(status_data["seeded_tickers"]) == {
        "AAPL",
        "MSFT",
        "NVDA",
        "AMZN",
        "GOOGL",
        "META",
        "TSLA",
    }


@pytest.mark.asyncio
async def test_demo_auth_login_and_me(client):
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "demo@kestrel.ai", "password": "kestrel-demo-2026"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    assert token

    me_resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    me = me_resp.json()
    assert me["email"] == "demo@kestrel.ai"
    assert me["settings"]["theme"] == "dark"


@pytest.mark.asyncio
async def test_symbols_watchlists_and_bars(client, core_tickers):
    syms = await client.get("/api/v1/symbols?seeded_only=true")
    assert syms.status_code == 200
    tickers = {item["ticker"] for item in syms.json()}
    assert set(core_tickers).issubset(tickers)

    wls = await client.get("/api/v1/watchlists")
    assert wls.status_code == 200
    watchlists = wls.json()
    assert len(watchlists) >= 1
    assert len(watchlists[0]["items"]) == 7

    bars_resp = await client.get("/api/v1/market/bars?symbol=AAPL&timeframe=1d&limit=100")
    assert bars_resp.status_code == 200
    payload = bars_resp.json()
    assert payload["symbol"] == "AAPL"
    assert payload["is_simulated"] is True
    assert payload["count"] == 100
    assert len(payload["bars"]) == 100

    quotes_resp = await client.get("/api/v1/market/quotes?symbols=AAPL,MSFT,NVDA")
    assert quotes_resp.status_code == 200
    q_data = quotes_resp.json()
    assert q_data["is_simulated"] is True
    assert len(q_data["quotes"]) == 3


@pytest.mark.asyncio
async def test_phase2_indicators_patterns_rules_and_signals(client):
    # Indicators
    ind_resp = await client.get("/api/v1/market/indicators?symbol=AAPL&timeframe=1d&limit=180")
    assert ind_resp.status_code == 200
    ind_data = ind_resp.json()
    assert ind_data["is_simulated"] is True
    assert ind_data["latest"] is not None
    assert ind_data["latest"]["rsi_14"] is not None
    assert ind_data["latest"]["ema_9"] is not None
    assert ind_data["latest"]["atr_14"] is not None

    # All 27 patterns seeded
    pat_resp = await client.get("/api/v1/patterns")
    assert pat_resp.status_code == 200
    patterns = pat_resp.json()
    assert len(patterns) == 27

    # Immutable rule versioning
    rules_resp = await client.get("/api/v1/patterns/rules")
    assert rules_resp.status_code == 200
    rules = rules_resp.json()
    assert len(rules) == 27
    first_rule = rules[0]
    ver_resp = await client.post(
        f"/api/v1/patterns/rules/{first_rule['id']}/versions",
        json={
            "parameters": {**first_rule["active_version"]["parameters"], "custom_note_flag": 1},
            "notes": "Phase 2 test immutable version",
        },
    )
    assert ver_resp.status_code == 201
    updated_rule = ver_resp.json()
    assert updated_rule["active_version"]["version_number"] == 2
    assert len(updated_rule["versions"]) == 2
    assert all(v["is_immutable"] for v in updated_rule["versions"])

    # Scan + detections + signals
    scan_resp = await client.post("/api/v1/patterns/scan?symbol=NVDA&timeframe=1d")
    assert scan_resp.status_code == 200
    scan_data = scan_resp.json()
    assert scan_data["is_simulated"] is True
    assert scan_data["detections_count"] > 0

    det_resp = await client.get("/api/v1/patterns/detections?symbol=NVDA&timeframe=1d")
    assert det_resp.status_code == 200
    assert len(det_resp.json()) > 0

    sig_resp = await client.get("/api/v1/signals?symbol=NVDA&timeframe=1d")
    assert sig_resp.status_code == 200
    signals = sig_resp.json()
    assert len(signals) > 0
    assert signals[0]["risk_reward"] >= 1.5


@pytest.mark.asyncio
async def test_phase3_strategies_and_walk_forward_backtests(client):
    # Default strategy + version seeded
    st_resp = await client.get("/api/v1/strategies")
    assert st_resp.status_code == 200
    strategies = st_resp.json()
    assert len(strategies) >= 1
    st = strategies[0]
    assert st["slug"] == "kestrel-candlestick-v1"
    assert len(st["versions"]) >= 1

    # Create immutable strategy version v2
    v2_resp = await client.post(
        f"/api/v1/strategies/{st['id']}/versions",
        json={"parameters": {"stop_atr_mult": 1.25, "target_atr_mult": 2.75}},
    )
    assert v2_resp.status_code == 201
    v2 = v2_resp.json()
    assert v2["version_number"] == 2
    assert v2["is_immutable"] is True

    # Run walk-forward backtest against v2
    bt_resp = await client.post(
        "/api/v1/backtests",
        json={
            "strategy_version_id": v2["id"],
            "symbols": ["AAPL", "MSFT"],
            "timeframe": "1d",
            "limit": 180,
            "split_type": "walk_forward",
            "slippage_bps": 5.0,
            "commission_bps": 2.0,
        },
    )
    assert bt_resp.status_code == 201
    run = bt_resp.json()
    assert run["status"] == "completed"
    assert run["is_simulated"] is True
    assert set(run["splits"].keys()) == {"train", "validation", "out_of_sample"}
    assert "does not guarantee future results" in run["disclaimer"]
    assert len(run["equity_curve"]) > 0

    # List, detail, and trades endpoints
    list_resp = await client.get("/api/v1/backtests")
    assert list_resp.status_code == 200
    assert any(r["id"] == run["id"] for r in list_resp.json())

    detail_resp = await client.get(f"/api/v1/backtests/{run['id']}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == run["id"]

    trades_resp = await client.get(f"/api/v1/backtests/{run['id']}/trades")
    assert trades_resp.status_code == 200
    trades = trades_resp.json()
    assert len(trades) == run["total_trades"]
    if trades:
        assert all(t["is_simulated"] is True for t in trades)


@pytest.mark.asyncio
async def test_phase4_learning_heatmap_trades_and_proposals(client):
    # Heatmap across out_of_sample and all splits
    hm_resp = await client.get("/api/v1/learning/heatmap?split_type=all")
    assert hm_resp.status_code == 200
    hm = hm_resp.json()
    assert hm["is_simulated"] is True
    assert len(hm["regimes"]) == 5
    assert hm["kpis"]["sample_size"] > 0
    assert "do not guarantee future results" in hm["disclaimer"]

    # Hypothetical trades with regime & R-multiple
    ht_resp = await client.get("/api/v1/learning/hypothetical-trades?split_type=all")
    assert ht_resp.status_code == 200
    ht = ht_resp.json()
    assert len(ht) > 0
    assert "regime_bucket" in ht[0]
    assert "r_multiple" in ht[0]

    # Seeded / generated proposals queue + human-in-the-loop approve & reject
    prop_resp = await client.get("/api/v1/strategies/proposals")
    assert prop_resp.status_code == 200
    proposals = prop_resp.json()
    assert len(proposals) >= 1

    first = proposals[0]
    approve_resp = await client.post(f"/api/v1/strategies/proposals/{first['id']}/approve")
    assert approve_resp.status_code == 200
    approved = approve_resp.json()
    assert approved["proposal"]["status"] == "approved"
    assert approved["new_strategy_version"]["is_immutable"] is True

    if len(proposals) >= 2:
        second = proposals[1]
        reject_resp = await client.post(
            f"/api/v1/strategies/proposals/{second['id']}/reject",
            json={"reason": "Insufficient OOS sample"},
        )
        assert reject_resp.status_code == 200
        assert reject_resp.json()["status"] == "rejected"


@pytest.mark.asyncio
async def test_phase5_ml_models_and_grounded_analysis(client) -> None:
    models_resp = await client.get("/api/v1/models")
    assert models_resp.status_code == 200
    models = models_resp.json()
    assert len(models) >= 1
    assert set(models[0]["evaluations"].keys()) == {"train", "validation", "out_of_sample"}
    assert "not guaranteed" in models[0]["disclaimer"].lower()

    train_resp = await client.post(
        "/api/v1/models/train",
        json={"symbols": ["AAPL", "MSFT"], "timeframe": "1d", "limit": 120, "horizon_bars": 5},
    )
    assert train_resp.status_code == 201
    trained = train_resp.json()
    assert trained["is_simulated"] is True
    assert trained["evaluations"]["out_of_sample"]["sample_size"] > 0

    score_resp = await client.get("/api/v1/models/score?symbol=AAPL&timeframe=1d")
    assert score_resp.status_code == 200
    score = score_resp.json()
    assert 0.0 <= score["calibrated_probability"] <= 1.0
    assert len(score["top_drivers"]) == 5

    explain_resp = await client.post(
        "/api/v1/analysis/explain",
        json={"symbol": "AAPL", "timeframe": "1d", "question": "Summarize trend and pattern risk"},
    )
    assert explain_resp.status_code == 200
    brief = explain_resp.json()
    assert brief["symbol"] == "AAPL"
    assert "SIMULATED DATA" in brief["summary"]
    assert len(brief["citations"]) >= 1
    assert brief["log_id"] >= 1

    logs_resp = await client.get("/api/v1/analysis/logs?symbol=AAPL")
    assert logs_resp.status_code == 200
    logs = logs_resp.json()
    assert len(logs) >= 1
    assert logs[0]["symbol"] == "AAPL"


@pytest.mark.asyncio
async def test_phase6_paper_trading_and_audit_hardening(client) -> None:
    accts_resp = await client.get("/api/v1/paper/accounts")
    assert accts_resp.status_code == 200
    assert "x-request-id" in accts_resp.headers
    assert accts_resp.headers.get("x-content-type-options") == "nosniff"
    accts = accts_resp.json()
    assert len(accts) >= 1
    acct_id = accts[0]["id"]
    assert accts[0]["is_simulated"] is True

    buy_resp = await client.post(
        "/api/v1/paper/orders",
        json={
            "symbol": "MSFT",
            "side": "buy",
            "order_type": "market",
            "quantity": 5,
            "account_id": acct_id,
        },
    )
    assert buy_resp.status_code == 201
    buy_data = buy_resp.json()
    assert buy_data["order"]["status"] == "filled"
    assert buy_data["trade"]["symbol"] == "MSFT"

    pos_resp = await client.get(f"/api/v1/paper/positions?account_id={acct_id}")
    assert pos_resp.status_code == 200
    tickers = {p["symbol"] for p in pos_resp.json()}
    assert "MSFT" in tickers

    sell_resp = await client.post(
        "/api/v1/paper/orders",
        json={
            "symbol": "MSFT",
            "side": "sell",
            "order_type": "market",
            "quantity": 5,
            "account_id": acct_id,
        },
    )
    assert sell_resp.status_code == 201
    assert sell_resp.json()["order"]["status"] == "filled"

    trades_resp = await client.get(f"/api/v1/paper/trades?account_id={acct_id}")
    assert trades_resp.status_code == 200
    assert len(trades_resp.json()) >= 2

    audit_resp = await client.get("/api/v1/audit/logs?limit=20")
    assert audit_resp.status_code == 200
    actions = [row["action"] for row in audit_resp.json()]
    assert any(a.startswith("paper_order.") for a in actions)

    reset_resp = await client.post(f"/api/v1/paper/accounts/{acct_id}/reset")
    assert reset_resp.status_code == 200
    assert reset_resp.json()["cash_balance"] == 100000.0
    assert reset_resp.json()["open_positions_count"] == 0
