import logging
from datetime import date, datetime, timezone
from uuid import UUID

from dateutil.relativedelta import relativedelta
from libs.events.schemas import InsightGenerated, Topics
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.categories.models import Category
from app.core.config import settings
from app.core.outbox import write_outbox_event
from app.insights.models import Insight
from app.transactions.models import Transaction

logger = logging.getLogger(__name__)


def _category_totals(db: Session, user_id: UUID, start: date, end: date) -> dict[str, int]:
    rows = db.execute(
        select(Category.name, func.sum(-Transaction.amount_minor))
        .join(Transaction, Transaction.category_id == Category.id)
        .join(Account, Account.id == Transaction.account_id)
        .where(
            Account.user_id == user_id,
            Transaction.amount_minor < 0,
            Transaction.txn_date >= start,
            Transaction.txn_date < end,
        )
        .group_by(Category.name)
    ).all()
    return {name: int(total) for name, total in rows}


def _top_merchants(db: Session, user_id: UUID, start: date, end: date, limit: int = 5) -> list[tuple[str, int]]:
    rows = db.execute(
        select(Transaction.merchant_name, func.sum(-Transaction.amount_minor))
        .join(Account, Account.id == Transaction.account_id)
        .where(
            Account.user_id == user_id,
            Transaction.amount_minor < 0,
            Transaction.txn_date >= start,
            Transaction.txn_date < end,
        )
        .group_by(Transaction.merchant_name)
        .order_by(func.sum(-Transaction.amount_minor).desc())
        .limit(limit)
    ).all()
    return [(name, int(total)) for name, total in rows]


def _template_summary(current: dict[str, int], prior: dict[str, int], top_merchants: list[tuple[str, int]]) -> str:
    """Deterministic fallback used when OPENAI_API_KEY isn't set — a plain
    but genuinely useful summary rather than no insight at all."""
    total_current = sum(current.values())
    if not current:
        return "No spending recorded this period."

    biggest_category = max(current, key=current.get)  # type: ignore[arg-type]
    parts = [f"You spent ${total_current / 100:,.2f} this period, led by {biggest_category}."]

    if biggest_category in prior and prior[biggest_category] > 0:
        change_pct = (current[biggest_category] - prior[biggest_category]) / prior[biggest_category] * 100
        direction = "up" if change_pct >= 0 else "down"
        parts.append(f"That category is {direction} {abs(change_pct):.0f}% versus last period.")

    if top_merchants:
        top_name, top_amount = top_merchants[0]
        parts.append(f"Your top merchant was {top_name} at ${top_amount / 100:,.2f}.")

    return " ".join(parts)


def _ai_summary(current: dict[str, int], prior: dict[str, int], top_merchants: list[tuple[str, int]]) -> str | None:
    if not settings.openai_api_key:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        facts = (
            f"Spend by category this period (in dollars): {_format_amounts(current)}. "
            f"Spend by category last period: {_format_amounts(prior)}. "
            f"Top merchants this period: {_format_amounts(dict(top_merchants))}."
        )
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are writing a short, plain-language personal finance summary for one user, "
                        "based only on the numbers given. 2-4 sentences, no markdown, no greeting, no "
                        "advice — just what changed and by how much. Never invent numbers not provided."
                    ),
                },
                {"role": "user", "content": facts},
            ],
            max_tokens=150,
            temperature=0.3,
        )
        return (response.choices[0].message.content or "").strip() or None
    except Exception:
        logger.exception("OpenAI insight generation failed; falling back to template")
        return None


def _format_amounts(amounts: dict[str, int]) -> str:
    return ", ".join(f"{name}: ${value / 100:,.2f}" for name, value in amounts.items()) or "none"


def generate_insight_for_user(db: Session, user_id: UUID, as_of: date | None = None) -> Insight | None:
    as_of = as_of or datetime.now(timezone.utc).date()
    period_start = as_of.replace(day=1)
    period_end = period_start + relativedelta(months=1)
    prior_start = period_start - relativedelta(months=1)

    current = _category_totals(db, user_id, period_start, period_end)
    if not current:
        return None
    prior = _category_totals(db, user_id, prior_start, period_start)
    top_merchants = _top_merchants(db, user_id, period_start, period_end)

    summary = _ai_summary(current, prior, top_merchants) or _template_summary(current, prior, top_merchants)

    insight = Insight(user_id=user_id, period_start=period_start, period_end=period_end, summary=summary)
    db.add(insight)
    db.flush()

    write_outbox_event(
        db,
        topic=Topics.INSIGHTS_GENERATED,
        key=user_id,
        payload=InsightGenerated(
            user_id=user_id, period_start=period_start, period_end=period_end, summary=summary
        ).model_dump(mode="json"),
    )
    db.commit()
    db.refresh(insight)
    return insight
