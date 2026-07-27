from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from libs.events.schemas import Topics, TransactionIngested
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.auth.deps import get_current_user
from app.auth.models import User
from app.core.db import get_db
from app.core.idempotency import get_cached_response, store_response
from app.core.metrics import transactions_created_total
from app.core.outbox import write_outbox_event
from app.core.redis import cache_delete_prefix
from app.transactions.models import Transaction
from app.transactions.schemas import (
    TransactionCreate,
    TransactionRead,
    TransactionUpdate,
)

router = APIRouter(prefix="/api/v1/transactions", tags=["transactions"])


def _assert_owns_account(db: Session, account_id: UUID, user: User) -> None:
    account = db.scalar(select(Account).where(Account.id == account_id, Account.user_id == user.id))
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")


def _invalidate_aggregate_caches(user_id: UUID) -> None:
    cache_delete_prefix(f"budget_actual:{user_id}")
    cache_delete_prefix(f"networth:{user_id}")


def _get_owned_transaction(db: Session, transaction_id: UUID, user: User) -> Transaction:
    row = db.scalar(
        select(Transaction)
        .join(Account, Account.id == Transaction.account_id)
        .where(Transaction.id == transaction_id, Account.user_id == user.id)
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return row


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> Transaction:
    # A client retrying a timed-out request (e.g. a flaky mobile connection)
    # must not double-post the same transaction — replay the first response.
    cached = get_cached_response(idempotency_key)
    if cached is not None:
        return cached

    _assert_owns_account(db, payload.account_id, current_user)
    transaction = Transaction(**payload.model_dump())
    db.add(transaction)
    db.flush()

    # Only feed the auto-categorization pipeline if the user didn't already
    # pick a category themselves.
    if transaction.category_id is None:
        write_outbox_event(
            db,
            topic=Topics.TRANSACTIONS_INGESTED,
            key=current_user.id,
            payload=TransactionIngested(
                transaction_id=transaction.id,
                account_id=transaction.account_id,
                user_id=current_user.id,
                merchant_name=transaction.merchant_name,
                amount_minor=transaction.amount_minor,
                currency=transaction.currency,
                txn_date=transaction.txn_date,
            ).model_dump(mode="json"),
        )

    db.commit()
    db.refresh(transaction)

    transactions_created_total.labels(source="manual").inc()
    result = TransactionRead.model_validate(transaction).model_dump(mode="json")
    store_response(idempotency_key, result)
    _invalidate_aggregate_caches(current_user.id)
    return transaction


@router.get("", response_model=list[TransactionRead])
def list_transactions(
    account_id: UUID | None = None,
    category_id: UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Transaction]:
    stmt = (
        select(Transaction)
        .join(Account, Account.id == Transaction.account_id)
        .where(Account.user_id == current_user.id)
    )
    if account_id is not None:
        stmt = stmt.where(Transaction.account_id == account_id)
    if category_id is not None:
        stmt = stmt.where(Transaction.category_id == category_id)
    if date_from is not None:
        stmt = stmt.where(Transaction.txn_date >= date_from)
    if date_to is not None:
        stmt = stmt.where(Transaction.txn_date <= date_to)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Transaction.merchant_name.ilike(like))
    stmt = stmt.order_by(Transaction.txn_date.desc(), Transaction.created_at.desc())

    return list(db.scalars(stmt))


@router.get("/{transaction_id}", response_model=TransactionRead)
def get_transaction(
    transaction_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Transaction:
    return _get_owned_transaction(db, transaction_id, current_user)


@router.patch("/{transaction_id}", response_model=TransactionRead)
def update_transaction(
    transaction_id: UUID,
    payload: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Transaction:
    transaction = _get_owned_transaction(db, transaction_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(transaction, field, value)
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    _invalidate_aggregate_caches(current_user.id)
    return transaction


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    transaction = _get_owned_transaction(db, transaction_id, current_user)
    db.delete(transaction)
    db.commit()
    _invalidate_aggregate_caches(current_user.id)
