import enum
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, LargeBinary, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin


class InstitutionStatus(str, enum.Enum):
    active = "active"
    error = "error"
    revoked = "revoked"


class Institution(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "institutions"

    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    plaid_item_id: Mapped[str] = mapped_column(String(255), unique=True)
    plaid_institution_id: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(200))
    access_token_ciphertext: Mapped[bytes] = mapped_column(LargeBinary)
    status: Mapped[InstitutionStatus] = mapped_column(
        Enum(InstitutionStatus, name="institution_status"), default=InstitutionStatus.active
    )
    transactions_cursor: Mapped[str | None] = mapped_column(String(500), nullable=True)

    user = relationship("User")
