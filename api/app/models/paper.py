from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, BigIntPK, TimestampMixin, utc_now


class PaperAccount(TimestampMixin, Base):
    __tablename__ = "paper_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), default="KESTREL Paper Account", nullable=False)
    starting_cash: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), default=Decimal("100000.00"), nullable=False
    )
    cash_balance: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), default=Decimal("100000.00"), nullable=False
    )
    equity: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), default=Decimal("100000.00"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)


class PaperOrder(TimestampMixin, Base):
    __tablename__ = "paper_orders"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("paper_accounts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), index=True, nullable=False
    )
    side: Mapped[str] = mapped_column(String(8), nullable=False)  # buy | sell
    order_type: Mapped[str] = mapped_column(String(16), default="market", nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    limit_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)


class PaperPosition(TimestampMixin, Base):
    __tablename__ = "paper_positions"
    __table_args__ = (
        UniqueConstraint("account_id", "symbol_id", name="uq_paper_position_account_symbol"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("paper_accounts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), index=True, nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("0"), nullable=False)
    avg_entry_price: Mapped[Decimal] = mapped_column(
        Numeric(14, 4), default=Decimal("0"), nullable=False
    )
    unrealized_pnl: Mapped[Decimal] = mapped_column(
        Numeric(16, 4), default=Decimal("0"), nullable=False
    )


class SimulatedTrade(Base):
    __tablename__ = "simulated_trades"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("paper_accounts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    order_id: Mapped[int | None] = mapped_column(
        ForeignKey("paper_orders.id", ondelete="SET NULL"), nullable=True
    )
    symbol_id: Mapped[int] = mapped_column(
        ForeignKey("market_symbols.id", ondelete="CASCADE"), index=True, nullable=False
    )
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    fill_price: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    commission: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), default=Decimal("0"), nullable=False
    )
    filled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
