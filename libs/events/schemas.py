"""
Shared event contracts for Meridian's Kafka topics.

This module is the single source of truth for what a producer promises to
publish and what a consumer is allowed to assume. It's imported directly
(not duplicated) by every service that produces or consumes an event —
core-api, ingestion (via the outbox), enrichment-service, anomaly-service,
notification-service — so a breaking schema change fails a service's own
import/type checking instead of surfacing as a runtime KeyError three hops
downstream. See docs/adr/0007-transactional-outbox.md.
"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class Topics:
    TRANSACTIONS_INGESTED = "transactions.ingested"
    TRANSACTIONS_ENRICHED = "transactions.enriched"
    PRICES_UPDATED = "prices.updated"
    ALERTS_RAISED = "alerts.raised"
    INSIGHTS_GENERATED = "insights.generated"
    NETWORTH_SNAPSHOT_COMPLETED = "networth.snapshot.completed"


class TransactionIngested(BaseModel):
    """Published by the ingestion outbox after a raw transaction is
    persisted. Keyed by user_id for per-user ordering."""

    transaction_id: UUID
    account_id: UUID
    user_id: UUID
    merchant_name: str
    amount_minor: int
    currency: str
    txn_date: date


class TransactionEnriched(BaseModel):
    """Published by enrichment-service once a transaction has a category
    (and, once M9 lands, a confidence score for the categorization)."""

    transaction_id: UUID
    account_id: UUID
    user_id: UUID
    merchant_name: str
    amount_minor: int
    currency: str
    txn_date: date
    category_id: UUID | None
    category_name: str | None
    is_recurring: bool = False


class PricesUpdated(BaseModel):
    security_id: UUID
    symbol: str
    price_minor: int
    as_of: datetime


AlertType = Literal["duplicate_charge", "spend_spike", "subscription_price_increase", "budget_exceeded"]
AlertSeverity = Literal["info", "warning", "critical"]


class AlertRaised(BaseModel):
    user_id: UUID
    alert_type: AlertType
    severity: AlertSeverity
    title: str
    detail: str
    related_transaction_id: UUID | None = None


class InsightGenerated(BaseModel):
    user_id: UUID
    period_start: date
    period_end: date
    summary: str


class NetWorthSnapshotCompleted(BaseModel):
    user_id: UUID
    snapshot_date: date
    net_worth_minor: int


def to_json_bytes(event: BaseModel) -> bytes:
    return event.model_dump_json().encode("utf-8")


__all__ = [
    "Topics",
    "TransactionIngested",
    "TransactionEnriched",
    "PricesUpdated",
    "AlertRaised",
    "InsightGenerated",
    "NetWorthSnapshotCompleted",
    "to_json_bytes",
]
