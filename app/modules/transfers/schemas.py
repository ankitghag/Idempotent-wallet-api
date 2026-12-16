from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TransferCreate(BaseModel):
    source_wallet_id: UUID
    destination_wallet_id: UUID
    amount: Decimal = Field(gt=0, max_digits=19, decimal_places=4)


class TransferRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_wallet_id: UUID
    destination_wallet_id: UUID
    amount: Decimal
    currency: str
    status: str
    created_at: datetime
