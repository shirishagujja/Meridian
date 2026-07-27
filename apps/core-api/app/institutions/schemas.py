from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.institutions.models import InstitutionStatus


class LinkTokenResponse(BaseModel):
    link_token: str


class InstitutionCreate(BaseModel):
    public_token: str
    institution_name: str


class InstitutionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    status: InstitutionStatus
