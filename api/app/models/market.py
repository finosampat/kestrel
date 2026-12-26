from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BigIntPK, JSONType, TimestampMixin, utc_now


class MarketSymbol(TimestampMixin, Base):
    __tablename__ = "market_symbols"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    exchange: Mapped[str] = mapped_column(String(32), default="NASDAQ", nullable=False)
    sector: Mapped[str] = mapped_column(String(100), default="Unknown", nullable=False)
    sub_industry: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    asset_class: Mapped[str] = mapped_column(String(32), default="us_equity", nullable=False)
    is_sp500: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Watchlist(TimestampMixin, Base):
    __tablename__ = "watchlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    items: Mapped[list[WatchlistSymbol]] = relationship(
        back_populates="watchlist", cascade="all, delete-orphan", order_by="WatchlistSymbol.sort_order"
    )


class WatchlistSymbol(Base):
    __tablename__ = "watchlist_symbols"
    __table_args__ = (
        UniqueConstraint("watchlist_id", "symbol_id", name="uq_watchlist_symbol"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    watchlist_id: Mapped[int] = mapped_column(
        ForeignKey("watchlists.id", ondelete="CASCADE"), index=True, nullable=False
    )
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    watchlist: Mapped[Watchlist] = relationship(back_populates="items")
    symbol: Mapped[MarketSymbol] = relationship()


class MarketDataSource(TimestampMixin, Base):
    __tablename__ = "market_data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(32), nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    config_meta: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)


class MarketDataHealth(Base):
    __tablename__ = "market_data_health"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("market_data_sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="healthy", nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_bar_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )


class MarketCandle(Base):
    __tablename__ = "market_candles"
    __table_args__ = (
        UniqueConstraint(
            "symbol_id", "timeframe", "timestamp", "source_id", name="uq_market_candle_provenance"
        ),
        Index("ix_market_candles_lookup", "symbol_id", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[int] = mapped_column(
        ForeignKey("market_data_sources.id", ondelete="CASCADE"), nullable=False
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, nullable=False)
    vwap: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class MarketQuote(Base):
    __tablename__ = "market_quotes"
    __table_args__ = (
        Index("ix_market_quotes_symbol_time", "symbol_id", "quoted_at"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[int] = mapped_column(
        ForeignKey("market_data_sources.id", ondelete="CASCADE"), nullable=False
    )
    bid: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    ask: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    last_price: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    prev_close: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    change_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    quoted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
