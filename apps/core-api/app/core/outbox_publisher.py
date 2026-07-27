import json
import logging

from sqlalchemy import func, select

from app.core.db import SessionLocal
from app.core.kafka import flush, publish
from app.core.metrics import outbox_pending
from app.core.outbox import OutboxEvent

logger = logging.getLogger(__name__)


def publish_pending_outbox_events(batch_size: int = 100) -> int:
    """Poll-based outbox publisher. Runs on a short interval (see
    core/scheduler.py) — see docs/adr/0007-transactional-outbox.md for why
    this exists instead of publishing directly at write time."""
    db = SessionLocal()
    published_count = 0
    try:
        events = list(
            db.scalars(
                select(OutboxEvent)
                .where(OutboxEvent.published.is_(False))
                .order_by(OutboxEvent.created_at)
                .limit(batch_size)
            )
        )
        for event in events:
            try:
                publish(
                    event.topic,
                    key=event.key,
                    value=json.dumps(event.payload).encode("utf-8"),
                    headers=event.trace_headers,
                )
                event.published = True
                db.add(event)
                published_count += 1
            except Exception:
                logger.exception("Failed to publish outbox event %s (topic=%s)", event.id, event.topic)
        db.commit()
        flush(timeout=2.0)

        remaining = db.scalar(select(func.count()).select_from(OutboxEvent).where(OutboxEvent.published.is_(False)))
        outbox_pending.set(remaining or 0)
    finally:
        db.close()
    return published_count
