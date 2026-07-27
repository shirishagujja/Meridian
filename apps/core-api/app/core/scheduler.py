import logging

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select

from app.auth.models import User
from app.core.db import SessionLocal
from app.core.outbox_publisher import publish_pending_outbox_events
from app.insights.service import generate_insight_for_user
from app.institutions.models import Institution, InstitutionStatus
from app.institutions.service import sync_institution
from app.networth.service import compute_and_store_snapshot

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def _daily_net_worth_snapshots() -> None:
    db = SessionLocal()
    try:
        for user_id in db.scalars(select(User.id)):
            try:
                compute_and_store_snapshot(db, user_id)
            except Exception:
                logger.exception("Failed to compute net worth snapshot for user %s", user_id)
    finally:
        db.close()


def _sync_all_institutions() -> None:
    db = SessionLocal()
    try:
        institutions = db.scalars(select(Institution).where(Institution.status == InstitutionStatus.active))
        for institution in institutions:
            try:
                sync_institution(db, institution)
            except Exception:
                logger.exception("Failed to sync institution %s", institution.id)
    finally:
        db.close()


def _monthly_insights() -> None:
    db = SessionLocal()
    try:
        for user_id in db.scalars(select(User.id)):
            try:
                generate_insight_for_user(db, user_id)
            except Exception:
                logger.exception("Failed to generate insight for user %s", user_id)
    finally:
        db.close()


def start_scheduler() -> None:
    scheduler.add_job(_daily_net_worth_snapshots, "cron", hour=2, minute=0, id="daily_net_worth_snapshots")
    scheduler.add_job(_sync_all_institutions, "interval", hours=6, id="sync_all_institutions")
    scheduler.add_job(publish_pending_outbox_events, "interval", seconds=3, id="publish_pending_outbox_events")
    scheduler.add_job(_monthly_insights, "cron", day=1, hour=3, minute=0, id="monthly_insights")
    scheduler.start()


def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)
