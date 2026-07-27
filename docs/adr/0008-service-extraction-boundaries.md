# 0008: What actually got extracted at the Kafka pivot, and why

## Status
Accepted

## Context
The original milestone plan called this step "extract ingestion and
enrichment into services." Once Kafka was wired in, ingestion (Plaid
linking + sync) turned out not to be a good extraction candidate yet:
it's a single synchronous call path (webhook or scheduled sync → Plaid API
→ write rows), it doesn't share a failure domain with anything else in
core-api, and splitting it would add a network hop and a second
Plaid-credential-holding process for no isolation benefit at this scale.

What genuinely gained from separation:

- **Enrichment** — calls an LLM (M9) and runs categorization logic that
  changes independently of core-api's CRUD surface. A slow OpenAI call
  should never block a user's transaction-create request.
- **Anomaly detection** — CPU-bound stream processing over every enriched
  transaction; scales independently of API traffic.
- **Notifications** — fans out to WebSocket/email; must never be able to
  block or slow down money-data processing upstream.

## Decision
Ingestion (Plaid linking, sync, the outbox write) stays inside core-api.
`enrichment-service`, `anomaly-service`, and `notification-service` are
real, separately-built-and-deployed containers, each with its own
`Dockerfile` and `requirements.txt`, connected only by Kafka topics and a
shared (not shared-code) Postgres database — see `libs/events` for the
contract they agree on.

All four services currently point at the same Postgres instance. That's a
deliberate simplification for this stage, not a design endpoint: each
service only touches the columns it owns (enrichment writes
`transactions.category_id`; anomaly writes to `alerts`; core-api owns
everything else), defined via lightweight local `Table` objects rather than
importing core-api's ORM models — so a future move to separate databases
per service is a connection-string change, not a rewrite.

## Consequences
- The saga/pipeline in `docs/` (transactions.ingested →
  transactions.enriched → alerts.raised → notification) is real and
  independently scalable exactly where scaling matters.
- "Ingestion" as a named service doesn't exist. If Plaid's rate limits or
  sync volume ever become their own operational problem, extracting it is
  a well-understood, low-risk move at that point — not before.
