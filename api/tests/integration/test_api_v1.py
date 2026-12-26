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
    assert set(status_data["seeded_tickers"]) == {"AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"}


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
