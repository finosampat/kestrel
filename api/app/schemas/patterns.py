from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class PatternRuleVersionOut(BaseModel):
    id: int
    rule_id: int
    version_number: int
    parameters: dict
    checksum: str
    notes: str
    is_immutable: bool
    created_at: datetime


class PatternRuleOut(BaseModel):
    id: int
    pattern_id: int
    pattern_slug: str
    pattern_name: str
    direction: str
    category: str
    candle_count: int
    name: str
    is_enabled: bool
    active_version_id: int | None
    active_version: PatternRuleVersionOut | None = None
    versions: list[PatternRuleVersionOut] = Field(default_factory=list)


class PatternRuleVersionCreateRequest(BaseModel):
    parameters: dict
    notes: str = Field(default="", max_length=500)


class CandlestickPatternOut(BaseModel):
    id: int
    slug: str
    name: str
    category: str
    direction: str
    candle_count: int
    description: str
    is_active: bool
    rule_id: int | None = None
    active_version_number: int | None = None
    parameters: dict = Field(default_factory=dict)


class DetectedPatternOut(BaseModel):
    id: int
    symbol: str
    pattern_slug: str
    pattern_name: str
    category: str
    direction: str
    timeframe: str
    candle_timestamp: datetime
    time: int
    confidence: float
    rule_version_id: int
    rule_version_number: int
    metrics: dict
    is_simulated: bool
    source_code: str


class PatternScanResponse(BaseModel):
    symbol: str
    timeframe: str
    source_code: str
    is_simulated: bool
    detections_count: int
    signals_count: int
    detections: list[DetectedPatternOut]
