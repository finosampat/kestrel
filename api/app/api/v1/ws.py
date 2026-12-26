import asyncio
import json
from datetime import UTC, datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.providers.base import CORE_SIMULATED_TICKERS
from app.providers.registry import get_active_provider

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/market")
async def market_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    provider = get_active_provider()
    subscribed: list[str] = list(CORE_SIMULATED_TICKERS)
    tick_seq = 0

    try:
        while True:
            try:
                raw = await asyncio.wait_for(websocket.receive_text(), timeout=3.0)
                msg = json.loads(raw)
                if msg.get("action") == "subscribe" and isinstance(msg.get("symbols"), list):
                    cleaned = [str(s).upper().strip() for s in msg["symbols"] if str(s).strip()]
                    if cleaned:
                        subscribed = cleaned[:25]
            except TimeoutError:
                pass

            tick_seq += 1
            updates = []
            for sym in subscribed[:10]:
                try:
                    q = await provider.fetch_quote(sym)
                    updates.append(
                        {
                            "ticker": q.ticker,
                            "last_price": float(q.last_price),
                            "bid": float(q.bid),
                            "ask": float(q.ask),
                            "change_pct": float(q.change_pct),
                            "volume": q.volume,
                            "quoted_at": q.quoted_at.isoformat(),
                            "source_code": q.source_code,
                            "is_simulated": q.is_simulated,
                        }
                    )
                except Exception:
                    continue

            await websocket.send_json(
                {
                    "type": "quote_batch",
                    "seq": tick_seq,
                    "timestamp": datetime.now(UTC).isoformat(),
                    "source_code": provider.source_code,
                    "is_simulated": provider.is_simulated,
                    "quotes": updates,
                }
            )
    except WebSocketDisconnect:
        return
