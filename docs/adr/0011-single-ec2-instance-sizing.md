# 0011: t3.large for the single-EC2 portfolio deployment, based on measured memory

## Status
Accepted

## Context
The full stack is 13 long-running containers locally (postgres, redis,
redpanda, core-api, enrichment-service, anomaly-service,
notification-service, market-data-service, tempo, prometheus, loki,
promtail, grafana), plus two more in production that don't run in local
dev: the Next.js frontend built for production, and an nginx reverse
proxy. Picking an instance size by guessing is how you either overpay or
get OOM-killed during a demo.

## Measured data
`docker stats --no-stream` against the actual running local stack (idle,
i.e. no active user traffic) gave real RSS numbers, not estimates:

| Container | Idle RSS |
|---|---|
| postgres | 33.6 MiB |
| redis | 4.5 MiB |
| redpanda | 179.2 MiB |
| core-api | 157.7 MiB |
| enrichment-service | 65.8 MiB |
| anomaly-service | 62.9 MiB |
| notification-service | 33.0 MiB |
| market-data-service | 56.2 MiB |
| tempo | 39.0 MiB |
| prometheus | 23.6 MiB |
| loki | 55.6 MiB |
| promtail | 38.2 MiB |
| grafana | 60.0 MiB |
| **Total, idle** | **~809 MiB** |

809 MiB idle would fit comfortably on a t3.medium (4 GiB). That number is
the wrong one to size against, for three reasons:

1. **Idle is not the workload.** core-api under `--reload` (dev-only, removed
   in prod) and with zero concurrent requests is not what it looks like
   serving real traffic during a demo or interview walkthrough.
2. **Prometheus, Loki, and Tempo grow with retention, not usage right now.**
   They've been running a few hours with almost no data. Metric cardinality,
   log volume, and trace volume all accumulate over days of uptime — this
   is exactly the kind of number that looks fine on day one and doesn't on
   day thirty.
3. **A resource *limit* has to cover the worst case that's still considered
   normal, not the common case.** Setting `deploy.resources.limits.memory`
   at the idle-measured value means the very first traffic spike gets a
   container OOM-killed.

## Decision
Container memory **limits** (not idle measurements) set in
`deploy/docker-compose.prod.yml`, sized with headroom over the measured
baseline:

| Container | Limit |
|---|---|
| postgres | 512 MiB |
| redis | 256 MiB |
| redpanda | 768 MiB |
| core-api | 512 MiB |
| enrichment-service | 384 MiB |
| anomaly-service | 256 MiB |
| notification-service | 192 MiB |
| market-data-service | 256 MiB |
| tempo | 384 MiB |
| prometheus | 512 MiB |
| loki | 384 MiB |
| promtail | 128 MiB |
| grafana | 256 MiB |
| web (Next.js, prod build) | 384 MiB |
| nginx | 64 MiB |
| **Total limits** | **~5,248 MiB (5.13 GiB)** |

Add OS + Docker daemon + SSM agent overhead (~0.6–0.8 GiB measured typical
for Ubuntu 22.04) and the total committed footprint is **~5.8–6.0 GiB**.

- **t3.medium (4 GiB)**: the limit sum alone (5.13 GiB) already exceeds
  total RAM before any OS overhead. Does not fit safely. Rejected.
- **t3.large (8 GiB)**: ~5.8–6.0 GiB committed leaves ~2–2.2 GiB (25–28%)
  headroom for burst traffic, connection pool growth, and metric/log/trace
  volume growth over uptime. This is the default.

A 2 GiB swap file is also provisioned in `user_data.sh.tftpl` as a second
line of defense — it turns a marginal memory spike into degraded
performance instead of an OOM kill, at no additional AWS cost since it
uses space already on the provisioned EBS volume.

## Consequences
- Retention limits matter as much as memory limits: Prometheus is
  configured with `--storage.tsdb.retention.time=7d`, and Loki/Tempo keep
  their existing bounded retention, specifically so the "grows with
  uptime" services in the table above don't eventually exceed their limit
  on their own.
- If real usage ever justifies it, `t3.xlarge` is the next step up — but
  that's a decision to make from actual `docker stats` data collected in
  production, the same method used here, not another guess.
