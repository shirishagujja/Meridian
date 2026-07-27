from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import RefreshToken, User
from app.auth.schemas import UserCreate
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    refresh_token_expiry,
    verify_password,
)


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str


def register_user(db: Session, payload: UserCreate) -> User:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or user.password_hash is None or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return user


def issue_token_pair(db: Session, user: User, family_id: UUID | None = None) -> TokenPair:
    """Issue a fresh access token and a new refresh token. A missing family_id
    starts a new rotation family (i.e. a new login/session)."""
    raw_refresh_token = generate_refresh_token()
    record = RefreshToken(
        user_id=user.id,
        family_id=family_id or uuid4(),
        token_hash=hash_refresh_token(raw_refresh_token),
        expires_at=refresh_token_expiry(),
    )
    db.add(record)
    db.commit()

    return TokenPair(access_token=create_access_token(user.id), refresh_token=raw_refresh_token)


def rotate_refresh_token(db: Session, raw_refresh_token: str) -> TokenPair:
    token_hash = hash_refresh_token(raw_refresh_token)
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    if record is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    if record.revoked or record.used:
        # Reuse of a rotated-away or revoked token: treat as theft, kill the whole family.
        _revoke_family(db, record.family_id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token reuse detected")

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        # SQLite (used in tests) doesn't persist tzinfo the way Postgres does.
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    record.used = True
    db.add(record)
    db.commit()

    user = db.get(User, record.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")

    return issue_token_pair(db, user, family_id=record.family_id)


def revoke_refresh_token(db: Session, raw_refresh_token: str) -> None:
    token_hash = hash_refresh_token(raw_refresh_token)
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if record is not None:
        _revoke_family(db, record.family_id)


def _revoke_family(db: Session, family_id: UUID) -> None:
    db.query(RefreshToken).filter(RefreshToken.family_id == family_id).update({"revoked": True})
    db.commit()
