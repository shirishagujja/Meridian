from uuid import UUID

from sqlalchemy import JSON, Boolean, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.db import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.core.tracing import capture_trace_headers


class OutboxEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Written in the same DB transaction as the business write it
    accompanies. See docs/adr/0007-transactional-outbox.md."""

    __tablename__ = "outbox_events"

    topic: Mapped[str] = mapped_column(String(120), index=True)
    key: Mapped[str] = mapped_column(String(120))
    payload: Mapped[dict] = mapped_column(JSON)
    # W3C traceparent, captured at write time (the only moment the original
    # request's trace context is available) and replayed as Kafka message
    # headers when the poller publishes — see docs/adr/0009-trace-propagation.md.
    trace_headers: Mapped[dict] = mapped_column(JSON, default=dict)
    published: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


def write_outbox_event(db: Session, topic: str, key: str | UUID, payload: dict) -> None:
    """Caller is responsible for committing — this is meant to be added to
    the same db.commit() as the business write it accompanies."""
    db.add(OutboxEvent(topic=topic, key=str(key), payload=payload, trace_headers=capture_trace_headers()))
