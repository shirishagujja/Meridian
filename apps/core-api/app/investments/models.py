from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Security(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "securities"

    symbol: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    latest_price_minor: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    latest_price_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityPrice(UUIDPrimaryKeyMixin, Base):
    """Daily close price history — powers price charts and lets Analytics
    recompute portfolio value as of any past date."""

    __tablename__ = "security_prices"
    __table_args__ = (UniqueConstraint("security_id", "price_date", name="uq_security_price_date"),)

    security_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("securities.id", ondelete="CASCADE"), index=True)
    price_date: Mapped[date] = mapped_column(Date)
    close_price_minor: Mapped[int] = mapped_column(BigInteger)


class Holding(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "holdings"

    account_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    security_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("securities.id"), index=True)
    quantity: Mapped[float] = mapped_column(Numeric(18, 6, asdecimal=False))
    cost_basis_minor: Mapped[int] = mapped_column(BigInteger)

    security = relationship("Security")


class Watchlist(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "watchlist_items"
    __table_args__ = (UniqueConstraint("user_id", "security_id", name="uq_watchlist_user_security"),)

    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    security_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("securities.id"), index=True)

    security = relationship("Security")
