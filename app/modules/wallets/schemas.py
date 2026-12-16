from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WalletCreate(BaseModel):
    owner_id: str = Field(min_length=1, max_length=255)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern="^[A-Z]{3}$")


class WalletRead(BaseModel):
    # ConifgDict() is use to set behaviour of our model . By defualt pydantic work with dict . But from_attribute accept object instead of dict. 
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: str
    currency: str
    balance: Decimal
    created_at: datetime
