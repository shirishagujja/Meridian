# 0009: Manual trace propagation through Kafka message headers

## Status
Accepted

## Context
OpenTelemetry's FastAPI instrumentation gives a trace for free across an
HTTP request. It does nothing for what happens after that request returns
201 and the actual work (categorization, anomaly detection) continues
asynchronously through Kafka minutes — or seconds — later. Without doing
anything extra, "why did this transaction take 4 minutes to show up
categorized" is unanswerable: the enrichment-service span and the original
request span are two disconnected traces with no way to correlate them.

## Decision
- `app/core/tracing.py:capture_trace_headers()` calls
  `opentelemetry.propagate.inject()` at the moment an outbox row is written
  (the only point the original request's trace context still exists) and
  stores the resulting W3C `traceparent` in a new `outbox_events.trace_headers`
  JSON column.
- The outbox publisher (`app/core/outbox_publisher.py`) replays those as
  real Kafka message headers when it publishes — not as part of the JSON
  payload, which is only ever the business event contract.
- Each consumer service (enrichment, anomaly) extracts the header on
  receipt and continues the same trace, so a single trace in Tempo shows
  the full path: HTTP request → outbox write → Kafka publish →
  enrichment → Kafka publish → anomaly detection.

## Consequences
- Every hop from here on has to remember to propagate headers forward
  the same way notification-service and market-data-service currently
  don't carry a trace forward — they're leaf/producer nodes in the graph
  today (notification-service ends the chain by writing to Redis, not
  Kafka; market-data-service starts a new chain on its own schedule rather
  than continuing a request), so this was a deliberate scope cut, not an
  oversight, but it's the first thing to fix if either takes on a
  Kafka-forwarding role later.
- This is the same reason distributed tracing is harder than it looks:
  HTTP frameworks give you propagation for free via headers middleware;
  message queues never do, and skipping this step is exactly how you end
  up with "traces" that are really just five separate single-hop spans.
