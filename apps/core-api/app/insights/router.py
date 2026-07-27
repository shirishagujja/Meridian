from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.auth.models import User
from app.core.db import get_db
from app.insights import service
from app.insights.models import Insight
from app.insights.schemas import InsightRead

router = APIRouter(prefix="/api/v1/insights", tags=["insights"])


@router.get("/latest", response_model=InsightRead)
def get_latest_insight(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Insight:
    insight = db.scalar(
        select(Insight).where(Insight.user_id == current_user.id).order_by(Insight.created_at.desc())
    )
    if insight is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No insights generated yet")
    return insight


@router.post("/generate", response_model=InsightRead)
def generate_insight(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Insight:
    """Insights normally generate on the scheduler's monthly cron — this
    lets a user (or this app's demo/testing flow) trigger one on demand
    instead of waiting for the 1st of the month."""
    insight = service.generate_insight_for_user(db, current_user.id)
    if insight is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No categorized spending this period to summarize yet",
        )
    return insight
