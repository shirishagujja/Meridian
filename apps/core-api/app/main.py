from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app.accounts.router import router as accounts_router
from app.alerts.router import router as alerts_router
from app.auth.router import router as auth_router
from app.budgets.router import router as budgets_router
from app.categories.router import router as categories_router
from app.core.config import settings
from app.core.db import engine
from app.core.rate_limit import RateLimitMiddleware
from app.core.scheduler import start_scheduler, stop_scheduler
from app.core.tracing import setup_tracing
from app.goals.router import router as goals_router
from app.insights.router import router as insights_router
from app.institutions.router import router as institutions_router
from app.investments.router import router as investments_router
from app.networth.router import router as networth_router
from app.notifications.router import router as notifications_router
from app.transactions.router import router as transactions_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.environment != "test":
        start_scheduler()
    yield
    if settings.environment != "test":
        stop_scheduler()


app = FastAPI(title="Meridian Core API", version="0.1.0", lifespan=lifespan)

# Middleware order matters: the most-recently-added ends up outermost. CORS
# must wrap the rate limiter so a 429 response still carries CORS headers —
# otherwise the browser reports a CORS failure instead of the real 429.
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(transactions_router)
app.include_router(categories_router)
app.include_router(institutions_router)
app.include_router(budgets_router)
app.include_router(goals_router)
app.include_router(investments_router)
app.include_router(networth_router)
app.include_router(alerts_router)
app.include_router(notifications_router)
app.include_router(insights_router)

Instrumentator().instrument(app).expose(app)
setup_tracing(app, engine)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
