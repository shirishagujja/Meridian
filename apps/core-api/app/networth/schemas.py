from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NetWorthSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    snapshot_date: date
    assets_minor: int
    liabilities_minor: int
    net_worth_minor: int
