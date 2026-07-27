from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.requests import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import service
from app.auth.deps import get_current_user
from app.auth.models import User
from app.auth.schemas import AccessTokenResponse, UserCreate, UserLogin, UserRead
from app.core.config import settings
from app.core.db import get_db
from app.core.security import decode_access_token

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

_REFRESH_COOKIE_NAME = "meridian_refresh_token"
_REFRESH_COOKIE_PATH = "/api/v1/auth"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=_REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
        path=_REFRESH_COOKIE_PATH,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
    )


@router.post("/register", response_model=AccessTokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, response: Response, db: Session = Depends(get_db)) -> AccessTokenResponse:
    user = service.register_user(db, payload)
    tokens = service.issue_token_pair(db, user)
    _set_refresh_cookie(response, tokens.refresh_token)
    return AccessTokenResponse(access_token=tokens.access_token, user=UserRead.model_validate(user))


@router.post("/login", response_model=AccessTokenResponse)
def login(payload: UserLogin, response: Response, db: Session = Depends(get_db)) -> AccessTokenResponse:
    user = service.authenticate_user(db, payload.email, payload.password)
    tokens = service.issue_token_pair(db, user)
    _set_refresh_cookie(response, tokens.refresh_token)
    return AccessTokenResponse(access_token=tokens.access_token, user=UserRead.model_validate(user))


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)) -> AccessTokenResponse:
    raw_refresh_token = request.cookies.get(_REFRESH_COOKIE_NAME)
    if raw_refresh_token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")

    tokens = service.rotate_refresh_token(db, raw_refresh_token)
    _set_refresh_cookie(response, tokens.refresh_token)

    user_id = UUID(decode_access_token(tokens.access_token)["sub"])
    user = db.scalar(select(User).where(User.id == user_id))
    return AccessTokenResponse(access_token=tokens.access_token, user=UserRead.model_validate(user))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    raw_refresh_token = request.cookies.get(_REFRESH_COOKIE_NAME)
    if raw_refresh_token is not None:
        service.revoke_refresh_token(db, raw_refresh_token)
    response.delete_cookie(_REFRESH_COOKIE_NAME, path=_REFRESH_COOKIE_PATH)


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(current_user)
