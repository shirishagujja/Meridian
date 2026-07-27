from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.auth.deps import get_current_user
from app.auth.models import User
from app.core.db import get_db
from app.investments.models import Holding, Security, Watchlist
from app.investments.schemas import (
    HoldingCreate,
    HoldingRead,
    WatchlistAdd,
    WatchlistRead,
)

router = APIRouter(prefix="/api/v1/investments", tags=["investments"])


def _get_or_create_security(db: Session, symbol: str, name: str) -> Security:
    symbol = symbol.upper()
    security = db.scalar(select(Security).where(Security.symbol == symbol))
    if security is None:
        security = Security(symbol=symbol, name=name)
        db.add(security)
        db.flush()
    return security


@router.post("/holdings", response_model=HoldingRead, status_code=status.HTTP_201_CREATED)
def create_holding(
    payload: HoldingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Holding:
    account = db.scalar(select(Account).where(Account.id == payload.account_id, Account.user_id == current_user.id))
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")

    security = _get_or_create_security(db, payload.symbol, payload.security_name)
    holding = Holding(
        account_id=account.id,
        security_id=security.id,
        quantity=payload.quantity,
        cost_basis_minor=payload.cost_basis_minor,
    )
    db.add(holding)
    db.commit()
    db.refresh(holding)
    return holding


@router.get("/holdings", response_model=list[HoldingRead])
def list_holdings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Holding]:
    return list(
        db.scalars(
            select(Holding).join(Account, Account.id == Holding.account_id).where(Account.user_id == current_user.id)
        )
    )


@router.delete("/holdings/{holding_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_holding(
    holding_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    holding = db.scalar(
        select(Holding)
        .join(Account, Account.id == Holding.account_id)
        .where(Holding.id == holding_id, Account.user_id == current_user.id)
    )
    if holding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Holding not found")
    db.delete(holding)
    db.commit()


@router.post("/watchlist", response_model=WatchlistRead, status_code=status.HTTP_201_CREATED)
def add_to_watchlist(
    payload: WatchlistAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Watchlist:
    security = _get_or_create_security(db, payload.symbol, payload.security_name)
    existing = db.scalar(
        select(Watchlist).where(Watchlist.user_id == current_user.id, Watchlist.security_id == security.id)
    )
    if existing is not None:
        return existing

    item = Watchlist(user_id=current_user.id, security_id=security.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/watchlist", response_model=list[WatchlistRead])
def list_watchlist(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Watchlist]:
    return list(db.scalars(select(Watchlist).where(Watchlist.user_id == current_user.id)))


@router.delete("/watchlist/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_watchlist(
    item_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    item = db.scalar(select(Watchlist).where(Watchlist.id == item_id, Watchlist.user_id == current_user.id))
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist item not found")
    db.delete(item)
    db.commit()
