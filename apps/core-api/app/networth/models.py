from datetime import date
from uuid import UUID

from sqlalchemy import BigInteger, Date, ForeignKey, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NetWorthSnapshot(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One row per user per day. Denormalized on purpose — the dashboard's
    net worth chart reads this table directly instead of re-summing every
    account balance and holding on every page load."""

    __tablename__ = "net_worth_snapshots"
    __table_args__ = (UniqueConstraint("user_id", "snapshot_date", name="uq_networth_user_date"),)

    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    snapshot_date: Mapped[date] = mapped_column(Date)
    assets_minor: Mapped[int] = mapped_column(BigInteger)
    liabilities_minor: Mapped[int] = mapped_column(BigInteger)
    net_worth_minor: Mapped[int] = mapped_column(BigInteger)
