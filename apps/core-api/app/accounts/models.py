import enum
from uuid import UUID

from sqlalchemy import BigInteger, Enum, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AccountType(str, enum.Enum):
    checking = "checking"
    savings = "savings"
    credit = "credit"
    investment = "investment"
    loan = "loan"
    cash = "cash"


class Account(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "accounts"

    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    institution_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    plaid_account_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(120))
    type: Mapped[AccountType] = mapped_column(Enum(AccountType, name="account_type"))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    current_balance_minor: Mapped[int] = mapped_column(BigInteger, default=0)

    user = relationship("User", back_populates="accounts")
    institution = relationship("Institution")
    transactions = relationship("Transaction", back_populates="account", cascade="all, delete-orphan")
