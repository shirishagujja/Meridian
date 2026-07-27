from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.auth.models import User
from app.core.db import get_db
from app.institutions import service
from app.institutions.models import Institution, InstitutionStatus
from app.institutions.plaid_client import PlaidNotConfigured
from app.institutions.schemas import (
    InstitutionCreate,
    InstitutionRead,
    LinkTokenResponse,
)

router = APIRouter(prefix="/api/v1/institutions", tags=["institutions"])


@router.post("/link-token", response_model=LinkTokenResponse)
def create_link_token(current_user: User = Depends(get_current_user)) -> LinkTokenResponse:
    try:
        return LinkTokenResponse(link_token=service.create_link_token(current_user))
    except PlaidNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("", response_model=InstitutionRead, status_code=status.HTTP_201_CREATED)
def link_institution(
    payload: InstitutionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Institution:
    try:
        return service.link_institution(db, current_user, payload.public_token, payload.institution_name)
    except PlaidNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get("", response_model=list[InstitutionRead])
def list_institutions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Institution]:
    return list(
        db.scalars(
            select(Institution).where(
                Institution.user_id == current_user.id, Institution.status != InstitutionStatus.revoked
            )
        )
    )


@router.post("/{institution_id}/sync", status_code=status.HTTP_200_OK)
def sync_institution(
    institution_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    institution = db.scalar(
        select(Institution).where(Institution.id == institution_id, Institution.user_id == current_user.id)
    )
    if institution is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")
    changed = service.sync_institution(db, institution)
    return {"transactions_changed": changed}


@router.delete("/{institution_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_institution(
    institution_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    service.unlink_institution(db, institution_id, current_user)
