# Meridian

```markdown
# Meridian

AI-powered personal finance platform for tracking spending, managing budgets, monitoring investments, and receiving personalized financial insights through a scalable, event-driven architecture.

## Phase Status

- **Phase 1 — Transaction tracking and financial data management:** Complete
- **Phase 2 — Budgeting, financial goals, and subscription monitoring:** Complete
- **Phase 3 — Automated transaction categorization and AI-powered recommendations:** Complete
- **Phase 4 — Spending analytics, cash-flow forecasting, and net-worth tracking:** Complete
- **Phase 5 — Investment portfolio monitoring and intelligent financial alerts:** Complete
- **Phase 6 — Event-driven processing and background financial analytics:** Complete
```


This covers all 12 milestones of the [full design](docs/): auth, accounts,
transactions, Plaid bank integration, budgets, goals, investments, net worth tracking,
Redis caching, an event-driven pipeline (Kafka/Redpanda) that auto-categorizes
transactions, detects anomalies, and pushes live alerts over WebSocket, live-ish
portfolio pricing, AI-generated monthly spending summaries, full observability
(metrics, logs, and distributed tracing across the async pipeline), CI, a chaos test
that proves the pipeline survives a mid-flight consumer crash, and infrastructure as
code for a real AWS deployment (Terraform + Helm, validated but not applied — see
below). See `docs/adr/` for the reasoning behind key decisions, including where the
design deviated from the original plan and why
(`0008-service-extraction-boundaries.md`).

## Stack

- **Backend:** FastAPI, SQLAlchemy 2.0, Alembic, Pydantic, PostgreSQL, Redis
- **Event pipeline:** Redpanda (Kafka API), confluent-kafka, a transactional outbox
  in core-api, three independent consumer services
- **Frontend:** Next.js, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, Zustand
- **Auth:** Self-implemented JWT (Argon2id password hashing, rotating refresh tokens
  with reuse detection via an httpOnly cookie)
- **Integrations (optional, degrade gracefully if unconfigured):** Plaid (bank
  linking, sandbox), OpenAI (merchant categorization + monthly insight narration),
  Twelve Data (portfolio/watchlist pricing)
- **Observability:** OpenTelemetry (traces, manually propagated through Kafka message
  headers), Prometheus, Grafana, Loki (via Promtail), Tempo

## Running locally

### Full stack (Docker)

```bash
docker compose up -d
```

This starts Postgres (`localhost:5433`), Redis (`localhost:6380`), Redpanda
(`localhost:19092`), the core API (`localhost:8000`), four Kafka consumer/poller
services (enrichment, anomaly detection, notifications, market data pricing), and the
observability stack — Prometheus (`localhost:9090`), Grafana (`localhost:3001`, no
login required), Loki, and Tempo. Alembic migrations and Kafka topic creation run
automatically. API docs at `http://localhost:8000/docs`.

Grafana ships with a provisioned "Meridian — Pipeline Overview" dashboard: request
rate/latency, business counters (transactions created, alerts by type, outbox
backlog), per-service throughput/error rates, and a live log stream. Every trace in
Tempo shows the full path a transaction actually took — HTTP request → database
writes → Kafka publish → enrichment → Kafka publish → anomaly detection — as one
trace, not four disconnected ones (see `docs/adr/0009-trace-propagation-through-kafka.md`
for how that's done, since Kafka has no built-in propagation the way HTTP does).

To exercise Plaid, the OpenAI-backed features, or live pricing, add your own free
sandbox/API keys to `apps/core-api/.env` and the root `.env` (see the `.env.example`
files) and restart the affected service. Without them, features degrade gracefully:
a clear 503 for Plaid, rule-based-only categorization and a templated (non-AI) monthly
summary without OpenAI, and holdings/watchlist entries simply show "no price yet"
without a market-data key.

### Backend tests

```bash
cd apps/core-api
python -m venv .venv
.venv/Scripts/activate  # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
pytest
```

### Frontend

```bash
cd web
npm install
cp .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

### Chaos test

```bash
docker compose up -d   # if not already running
python chaos/test_enrichment_recovery.py
```

Kills `enrichment-service` mid-pipeline, creates a transaction while it's dead,
confirms the transaction sits uncategorized (proving it's queued in Kafka, not
lost), restarts the service, and confirms it gets categorized once the consumer
group rejoins — the actual claim the outbox + Kafka architecture makes, checked
against the real stack rather than asserted in a doc.

## Infrastructure as code

`infra/terraform/` (VPC, EKS, RDS, ElastiCache, IAM/IRSA, KMS) and `infra/helm/`
(one chart for core-api, one generic chart for the four Kafka/poller services,
each with KEDA autoscaling on Kafka consumer lag where it matters) are real,
complete, and checked with `terraform validate` / `terraform fmt` / `helm lint` /
`helm template` — but never applied to real AWS, since that costs money and needs
credentials this project doesn't have. See
`docs/adr/0010-terraform-written-not-applied.md` for exactly what that does and
doesn't prove.

## CI

`.github/workflows/ci.yml` runs backend tests + a real-Postgres migration check,
frontend lint/typecheck/build, and — on `main` only — the chaos test above against
a freshly built `docker compose up` stack.

## Repository layout

```
meridian/
├── apps/core-api/            # FastAPI backend — auth, accounts, transactions,
│                                budgets, goals, investments, net worth, alerts,
│                                the transactional outbox, and the WebSocket gateway
├── services/
│   ├── enrichment-service/     # Kafka consumer: rules + AI-fallback categorization
│   ├── anomaly-service/        # Kafka consumer: duplicate/spike/price-increase detection
│   ├── notification-service/   # Kafka consumer: fans out alerts to Redis pub/sub
│   └── market-data-service/    # Scheduled poller: prices holdings + watchlist symbols
├── libs/events/                # Shared Pydantic event contracts (the topic schemas)
├── observability/               # Prometheus/Loki/Promtail/Tempo configs, Grafana provisioning
├── infra/
│   ├── terraform/                # VPC/EKS/RDS/ElastiCache/IAM modules + a dev environment
│   └── helm/                     # core-api chart + a shared worker chart for the 4 services
├── chaos/                          # Chaos test against the running stack
├── web/                             # Next.js dashboard
├── docker-compose.yml               # Full local stack
├── .github/workflows/                # CI
└── docs/adr/                          # Architecture decision records
```

## What's implemented

**Auth & accounts** — email/password + rotating refresh tokens with theft detection,
manual accounts, row-level authorization tested against cross-user access.

**Bank data** — Plaid Link integration, envelope-encrypted access token storage,
cursor-based transaction sync.

**Budgeting & investing** — budgets with a budget-vs-actual view, savings goals,
manual holdings/watchlist, a daily net-worth snapshot (denormalized rollup, not a
live recompute).

**Event-driven pipeline** — every new transaction (manual or Plaid-synced) is
written via a transactional outbox, published to Kafka, and flows through:
categorization (rules engine + optional OpenAI fallback, Redis-cached) →
anomaly detection (duplicate charges, spend spikes, subscription price increases)
→ live WebSocket alerts, with each stage a genuinely separate, independently
deployable service. See `docs/adr/0007-transactional-outbox.md` and
`0008-service-extraction-boundaries.md`.

**Investing** — a scheduled market-data poller batches every held/watchlisted symbol
into one rate-limit-aware request and publishes `prices.updated`.

**AI insights** — a monthly (or on-demand) narrative summary of spending, generated
from real aggregated numbers (never invented by the model), with a deterministic
template fallback when OpenAI isn't configured — so the feature is never fully dead.

**Performance & resilience** — Redis caching on the two expensive aggregate reads
(budget-vs-actual, net worth history), per-user rate limiting, and an
`Idempotency-Key` header on transaction creation so client retries can't double-post.

**Observability** — Prometheus metrics (HTTP + custom business counters) from every
service, structured logs shipped to Loki via Promtail, and OpenTelemetry traces that
survive the HTTP→Kafka boundary by carrying the W3C `traceparent` in the transactional
outbox and replaying it as Kafka message headers — verified end-to-end: one real
trace spans `POST /api/v1/transactions`, its database writes, and both downstream
Kafka consumers.
