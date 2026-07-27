from datetime import date
from uuid import UUID

from dateutil.relativedelta import relativedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.auth.deps import get_current_user
from app.auth.models import User
from app.budgets.models import Budget
from app.budgets.schemas import BudgetActual, BudgetRead, BudgetUpsert
from app.categories.models import Category
from app.core.db import get_db
from app.core.redis import cache_delete_prefix, cache_get, cache_set
from app.transactions.models import Transaction

_ACTUAL_CACHE_TTL_SECONDS = 60

router = APIRouter(prefix="/api/v1/budgets", tags=["budgets"])


def _month_start(value: date) -> date:
    return value.replace(day=1)


@router.put("", response_model=BudgetRead)
def upsert_budget(
    payload: BudgetUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Budget:
    month = _month_start(payload.month)
    budget = db.scalar(
        select(Budget).where(
            Budget.user_id == current_user.id,
            Budget.category_id == payload.category_id,
            Budget.month == month,
        )
    )
    if budget is None:
        budget = Budget(user_id=current_user.id, category_id=payload.category_id, month=month)
    budget.amount_minor = payload.amount_minor
    db.add(budget)
    db.commit()
    db.refresh(budget)
    cache_delete_prefix(f"budget_actual:{current_user.id}")
    return budget


@router.get("", response_model=list[BudgetRead])
def list_budgets(
    month: date,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Budget]:
    month_start = _month_start(month)
    return list(
        db.scalars(select(Budget).where(Budget.user_id == current_user.id, Budget.month == month_start))
    )


@router.get("/actual", response_model=list[BudgetActual])
def get_budget_vs_actual(
    month: date,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BudgetActual]:
    month_start = _month_start(month)
    cache_key = f"budget_actual:{current_user.id}:{month_start}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    month_end = month_start + relativedelta(months=1)

    budgets_by_category = {
        row.category_id: row.amount_minor
        for row in db.scalars(
            select(Budget).where(Budget.user_id == current_user.id, Budget.month == month_start)
        )
    }

    actual_rows = db.execute(
        select(Transaction.category_id, func.sum(-Transaction.amount_minor))
        .join(Account, Account.id == Transaction.account_id)
        .where(
            Account.user_id == current_user.id,
            Transaction.amount_minor < 0,
            Transaction.txn_date >= month_start,
            Transaction.txn_date < month_end,
        )
        .group_by(Transaction.category_id)
    ).all()
    actual_by_category: dict[UUID | None, int] = {row[0]: int(row[1]) for row in actual_rows}

    category_ids = {cid for cid in budgets_by_category} | {cid for cid in actual_by_category if cid is not None}
    if not category_ids:
        cache_set(cache_key, [], _ACTUAL_CACHE_TTL_SECONDS)
        return []

    categories = {c.id: c.name for c in db.scalars(select(Category).where(Category.id.in_(category_ids)))}

    result = [
        BudgetActual(
            category_id=category_id,
            category_name=categories.get(category_id, "Unknown"),
            budgeted_minor=budgets_by_category.get(category_id, 0),
            actual_minor=actual_by_category.get(category_id, 0),
        )
        for category_id in category_ids
    ]
    cache_set(cache_key, [item.model_dump(mode="json") for item in result], _ACTUAL_CACHE_TTL_SECONDS)
    return result
