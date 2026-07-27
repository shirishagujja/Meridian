from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class InsightRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    period_start: date
    period_end: date
    summary: str
    created_at: datetime
