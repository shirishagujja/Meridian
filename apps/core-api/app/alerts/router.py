from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.models import Alert
from app.alerts.schemas import AlertRead
from app.auth.deps import get_current_user
from app.auth.models import User
from app.core.db import get_db

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertRead])
def list_alerts(
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Alert]:
    stmt = select(Alert).where(Alert.user_id == current_user.id)
    if unread_only:
        stmt = stmt.where(Alert.read_at.is_(None))
    stmt = stmt.order_by(Alert.created_at.desc())
    return list(db.scalars(stmt))


@router.patch("/{alert_id}/read", response_model=AlertRead)
def mark_alert_read(
    alert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Alert:
    alert = db.scalar(select(Alert).where(Alert.id == alert_id, Alert.user_id == current_user.id))
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    alert.read_at = datetime.now(timezone.utc)
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert
