from datetime import date
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Transaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transactions"

    account_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("categories.id"), nullable=True)
    merchant_name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    txn_date: Mapped[date] = mapped_column(Date)
    pending: Mapped[bool] = mapped_column(Boolean, default=False)

    # Nullable and unique-per-account for now; becomes the Plaid dedupe key in M2.
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    account = relationship("Account", back_populates="transactions")
