from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BudgetUpsert(BaseModel):
    category_id: UUID
    month: date
    amount_minor: int


class BudgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category_id: UUID
    month: date
    amount_minor: int


class BudgetActual(BaseModel):
    category_id: UUID
    category_name: str
    budgeted_minor: int
    actual_minor: int
