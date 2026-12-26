from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class TradingSignalOut(BaseModel):
    id: int
    symbol: str
    timeframe: str
    signal_timestamp: datetime
    time: int
    direction: str
    status: str
    entry_price: float
    stop_loss: float
    target_price: float
    risk_reward: float
    confidence: float
    pattern_slug: str | None = None
    pattern_name: str | None = None
    rationale: dict
    is_simulated: bool
    source_code: str
