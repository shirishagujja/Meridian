from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import Account, AccountType
from app.investments.models import Holding, Security
from app.networth.models import NetWorthSnapshot

_LIABILITY_TYPES = {AccountType.credit, AccountType.loan}


def compute_and_store_snapshot(db: Session, user_id: UUID, as_of: date | None = None) -> NetWorthSnapshot:
    as_of = as_of or datetime.now(timezone.utc).date()

    account_balances = db.execute(
        select(Account.type, func.coalesce(func.sum(Account.current_balance_minor), 0)).where(
            Account.user_id == user_id
        ).group_by(Account.type)
    ).all()

    liabilities_minor = sum(total for acc_type, total in account_balances if acc_type in _LIABILITY_TYPES)
    asset_account_balance = sum(total for acc_type, total in account_balances if acc_type not in _LIABILITY_TYPES)

    holdings_value = db.execute(
        select(func.coalesce(func.sum(Holding.quantity * func.coalesce(Security.latest_price_minor, 0)), 0))
        .join(Security, Security.id == Holding.security_id)
        .join(Account, Account.id == Holding.account_id)
        .where(Account.user_id == user_id)
    ).scalar_one()

    assets_minor = int(asset_account_balance) + int(holdings_value)

    snapshot = db.scalar(
        select(NetWorthSnapshot).where(NetWorthSnapshot.user_id == user_id, NetWorthSnapshot.snapshot_date == as_of)
    )
    if snapshot is None:
        snapshot = NetWorthSnapshot(user_id=user_id, snapshot_date=as_of)

    snapshot.assets_minor = assets_minor
    snapshot.liabilities_minor = int(liabilities_minor)
    snapshot.net_worth_minor = assets_minor - int(liabilities_minor)
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    return snapshot
