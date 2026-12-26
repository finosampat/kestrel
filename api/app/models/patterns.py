from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPK, JSONType, TimestampMixin, utc_now


class CandlestickPattern(TimestampMixin, Base):
    __tablename__ = "candlestick_patterns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)  # reversal | continuation | indecision
    direction: Mapped[str] = mapped_column(String(16), nullable=False)  # bullish | bearish | neutral
    candle_count: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class PatternRule(TimestampMixin, Base):
    __tablename__ = "pattern_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pattern_id: Mapped[int] = mapped_column(
        ForeignKey("candlestick_patterns.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    active_version_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    pattern: Mapped[CandlestickPattern] = relationship()
    versions: Mapped[list[PatternRuleVersion]] = relationship(
        back_populates="rule",
        cascade="all, delete-orphan",
        order_by="PatternRuleVersion.version_number.desc()",
    )


class PatternRuleVersion(Base):
    __tablename__ = "pattern_rule_versions"
    __table_args__ = (
        UniqueConstraint("rule_id", "version_number", name="uq_pattern_rule_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_id: Mapped[int] = mapped_column(
        ForeignKey("pattern_rules.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parameters: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    notes: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    is_immutable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    rule: Mapped[PatternRule] = relationship(back_populates="versions")


class DetectedPattern(Base):
    __tablename__ = "detected_patterns"
    __table_args__ = (
        UniqueConstraint(
            "symbol_id",
            "pattern_id",
            "rule_version_id",
            "timeframe",
            "candle_timestamp",
            "source_code",
            name="uq_detected_pattern_event",
        ),
        Index("ix_detected_patterns_lookup", "symbol_id", "timeframe", "candle_timestamp"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), nullable=False
    )
    pattern_id: Mapped[int] = mapped_column(
        ForeignKey("candlestick_patterns.id", ondelete="CASCADE"), nullable=False
    )
    rule_version_id: Mapped[int] = mapped_column(
        ForeignKey("pattern_rule_versions.id", ondelete="CASCADE"), nullable=False
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    candle_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    metrics: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    source_code: Mapped[str] = mapped_column(String(64), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    pattern: Mapped[CandlestickPattern] = relationship()
    rule_version: Mapped[PatternRuleVersion] = relationship()


class TechnicalIndicator(Base):
    __tablename__ = "technical_indicators"
    __table_args__ = (
        UniqueConstraint(
            "symbol_id", "timeframe", "candle_timestamp", "source_code", name="uq_indicator_bar"
        ),
        Index("ix_technical_indicators_lookup", "symbol_id", "timeframe", "candle_timestamp"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), nullable=False
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    candle_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    rsi_14: Mapped[float | None] = mapped_column(Float, nullable=True)
    macd_line: Mapped[float | None] = mapped_column(Float, nullable=True)
    macd_signal: Mapped[float | None] = mapped_column(Float, nullable=True)
    macd_hist: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_sma_20: Mapped[float | None] = mapped_column(Float, nullable=True)
    relative_volume: Mapped[float | None] = mapped_column(Float, nullable=True)
    vwap: Mapped[float | None] = mapped_column(Float, nullable=True)
    ema_9: Mapped[float | None] = mapped_column(Float, nullable=True)
    ema_21: Mapped[float | None] = mapped_column(Float, nullable=True)
    ema_50: Mapped[float | None] = mapped_column(Float, nullable=True)
    ema_200: Mapped[float | None] = mapped_column(Float, nullable=True)
    atr_14: Mapped[float | None] = mapped_column(Float, nullable=True)
    bb_upper: Mapped[float | None] = mapped_column(Float, nullable=True)
    bb_middle: Mapped[float | None] = mapped_column(Float, nullable=True)
    bb_lower: Mapped[float | None] = mapped_column(Float, nullable=True)
    adx_14: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    source_code: Mapped[str] = mapped_column(String(64), nullable=False)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class TradingSignal(TimestampMixin, Base):
    __tablename__ = "trading_signals"
    __table_args__ = (
        Index("ix_trading_signals_lookup", "symbol_id", "timeframe", "signal_timestamp"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), nullable=False
    )
    detected_pattern_id: Mapped[int | None] = mapped_column(
        ForeignKey("detected_patterns.id", ondelete="SET NULL"), nullable=True
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    signal_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)  # bullish | bearish
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    entry_price: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    stop_loss: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    target_price: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    risk_reward: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    rationale: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    source_code: Mapped[str] = mapped_column(String(64), nullable=False)
