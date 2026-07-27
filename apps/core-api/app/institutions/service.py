from uuid import UUID

from fastapi import HTTPException, status
from libs.events.schemas import Topics, TransactionIngested
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import Account, AccountType
from app.auth.models import User
from app.core.encryption import decrypt, encrypt
from app.core.metrics import transactions_created_total
from app.core.outbox import write_outbox_event
from app.core.redis import cache_delete_prefix
from app.institutions import plaid_client
from app.institutions.models import Institution, InstitutionStatus
from app.transactions.models import Transaction

_PLAID_TYPE_MAP: dict[str, AccountType] = {
    "checking": AccountType.checking,
    "savings": AccountType.savings,
    "credit card": AccountType.credit,
    "credit": AccountType.credit,
    "loan": AccountType.loan,
    "investment": AccountType.investment,
    "brokerage": AccountType.investment,
}


def _map_account_type(plaid_type: str, plaid_subtype: str | None) -> AccountType:
    if plaid_subtype and plaid_subtype in _PLAID_TYPE_MAP:
        return _PLAID_TYPE_MAP[plaid_subtype]
    if plaid_type in _PLAID_TYPE_MAP:
        return _PLAID_TYPE_MAP[plaid_type]
    return AccountType.cash


def create_link_token(user: User) -> str:
    return plaid_client.create_link_token(str(user.id))


def link_institution(db: Session, user: User, public_token: str, institution_name: str) -> Institution:
    access_token, item_id = plaid_client.exchange_public_token(public_token)

    institution = Institution(
        user_id=user.id,
        plaid_item_id=item_id,
        plaid_institution_id="unknown",
        name=institution_name,
        access_token_ciphertext=encrypt(access_token),
    )
    db.add(institution)
    db.commit()
    db.refresh(institution)

    sync_institution(db, institution)
    return institution


def sync_institution(db: Session, institution: Institution) -> int:
    """Pull the latest transactions for an institution via Plaid's sync cursor.
    Returns the number of transactions added or modified."""
    access_token = decrypt(institution.access_token_ciphertext)
    result = plaid_client.sync_transactions(access_token, cursor=institution.transactions_cursor)

    accounts_by_plaid_id = {
        account.plaid_account_id: account
        for account in db.scalars(select(Account).where(Account.institution_id == institution.id))
    }

    for plaid_account in result["accounts"]:
        if plaid_account.account_id in accounts_by_plaid_id:
            continue
        account = Account(
            user_id=institution.user_id,
            institution_id=institution.id,
            plaid_account_id=plaid_account.account_id,
            name=plaid_account.name,
            type=_map_account_type(str(plaid_account.type), str(plaid_account.subtype) if plaid_account.subtype else None),
            currency=plaid_account.balances.iso_currency_code or "USD",
            current_balance_minor=round((plaid_account.balances.current or 0) * 100),
        )
        db.add(account)
        db.flush()
        accounts_by_plaid_id[plaid_account.account_id] = account

    changed = 0
    for plaid_txn in [*result["added"], *result["modified"]]:
        account = accounts_by_plaid_id.get(plaid_txn.account_id)
        if account is None:
            continue

        existing = db.scalar(select(Transaction).where(Transaction.external_id == plaid_txn.transaction_id))
        # Plaid convention: positive amount = money leaving the account. Our
        # convention (see transactions/schemas.py) is the opposite.
        amount_minor = -round(plaid_txn.amount * 100)

        if existing is None:
            transaction = Transaction(
                account_id=account.id,
                external_id=plaid_txn.transaction_id,
                merchant_name=plaid_txn.merchant_name or plaid_txn.name,
                amount_minor=amount_minor,
                currency=plaid_txn.iso_currency_code or "USD",
                txn_date=plaid_txn.date,
                pending=plaid_txn.pending,
            )
            db.add(transaction)
            db.flush()
            write_outbox_event(
                db,
                topic=Topics.TRANSACTIONS_INGESTED,
                key=institution.user_id,
                payload=TransactionIngested(
                    transaction_id=transaction.id,
                    account_id=account.id,
                    user_id=institution.user_id,
                    merchant_name=transaction.merchant_name,
                    amount_minor=transaction.amount_minor,
                    currency=transaction.currency,
                    txn_date=transaction.txn_date,
                ).model_dump(mode="json"),
            )
            transactions_created_total.labels(source="plaid").inc()
        else:
            existing.amount_minor = amount_minor
            existing.pending = plaid_txn.pending
            db.add(existing)
        changed += 1

    for removed in result["removed"]:
        db.query(Transaction).filter(Transaction.external_id == removed.transaction_id).delete()

    institution.transactions_cursor = result["next_cursor"]
    db.add(institution)
    db.commit()

    cache_delete_prefix(f"budget_actual:{institution.user_id}")
    cache_delete_prefix(f"networth:{institution.user_id}")
    return changed


def unlink_institution(db: Session, institution_id: UUID, user: User) -> None:
    institution = db.scalar(
        select(Institution).where(Institution.id == institution_id, Institution.user_id == user.id)
    )
    if institution is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")
    institution.status = InstitutionStatus.revoked
    db.add(institution)
    db.commit()
