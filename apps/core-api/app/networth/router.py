from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.auth.models import User
from app.core.db import get_db
from app.core.redis import cache_delete_prefix, cache_get, cache_set
from app.networth import service
from app.networth.models import NetWorthSnapshot
from app.networth.schemas import NetWorthSnapshotRead

router = APIRouter(prefix="/api/v1/networth", tags=["networth"])

_HISTORY_CACHE_TTL_SECONDS = 60


@router.get("", response_model=list[NetWorthSnapshotRead])
def get_net_worth_history(
    days: int = 90,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NetWorthSnapshot]:
    cache_key = f"networth:{current_user.id}:{days}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    since = datetime.now(timezone.utc).date() - timedelta(days=days)
    snapshots = list(
        db.scalars(
            select(NetWorthSnapshot)
            .where(NetWorthSnapshot.user_id == current_user.id, NetWorthSnapshot.snapshot_date >= since)
            .order_by(NetWorthSnapshot.snapshot_date)
        )
    )
    cache_set(
        cache_key,
        [NetWorthSnapshotRead.model_validate(s).model_dump(mode="json") for s in snapshots],
        _HISTORY_CACHE_TTL_SECONDS,
    )
    return snapshots


@router.post("/recompute", response_model=NetWorthSnapshotRead)
def recompute_net_worth(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NetWorthSnapshot:
    snapshot = service.compute_and_store_snapshot(db, current_user.id)
    cache_delete_prefix(f"networth:{current_user.id}")
    return snapshot
