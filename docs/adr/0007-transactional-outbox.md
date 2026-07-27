# 0007: Transactional outbox for publishing `transactions.ingested`

## Status
Accepted

## Context
Ingestion writes a transaction row to Postgres, then needs to tell the rest
of the system (enrichment, anomaly, analytics) that it exists. "Write to
Postgres, then publish to Kafka" has a well-known failure mode: the process
can crash, or Kafka can be briefly unreachable, between the two steps —
the transaction exists in the database but the event is never published,
and it silently never gets categorized, checked for anomalies, or rolled
into a budget.

## Decision
Every write that needs to notify the rest of the system also writes an
`outbox_events` row, in the *same* database transaction as the business
write. A separate poller (`app/core/outbox_publisher.py`) reads
unpublished rows, publishes them to the matching Kafka topic using the
shared contracts in `libs/events`, and marks them published — retrying
on failure since the row stays unpublished until it succeeds.

## Consequences
- At-least-once delivery: a crash between publish and marking-published
  can cause a duplicate publish. Every consumer in this system is written
  to be idempotent on `transaction_id` (or the relevant natural key) for
  exactly this reason.
- The poller adds latency (polling interval) versus a hypothetical
  synchronous dual-write — an acceptable tradeoff for a personal-finance
  pipeline where seconds of latency to "enriched" is invisible to the user,
  versus a lost or duplicated categorization which is not.
- A CDC-based approach (Debezium reading the Postgres WAL) would remove the
  polling interval entirely and is the natural next step if latency becomes
  a real requirement — noted as a future improvement, not implemented here.
