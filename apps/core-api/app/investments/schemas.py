from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SecurityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    symbol: str
    name: str
    latest_price_minor: int | None
    latest_price_at: datetime | None


class HoldingCreate(BaseModel):
    account_id: UUID
    symbol: str = Field(min_length=1, max_length=20)
    security_name: str = Field(min_length=1, max_length=200)
    quantity: float
    cost_basis_minor: int


class HoldingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    account_id: UUID
    quantity: float
    cost_basis_minor: int
    security: SecurityRead


class WatchlistAdd(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    security_name: str = Field(min_length=1, max_length=200)


class WatchlistRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    security: SecurityRead
