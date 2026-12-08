from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


class LedgerEntryCreate(BaseModel):
    external_user_id: str = Field(..., min_length=1, max_length=100, examples=["player_42"])
    currency_code: str = Field(..., min_length=2, max_length=10, examples=["GL"])
    entry_type: Literal["CREDIT", "DEBIT"] = Field(..., examples=["CREDIT"])
    amount: int = Field(..., gt=0, description="Positive amount in minor units", examples=[500])
    reference: str | None = Field(None, max_length=255, examples=["match_99_reward"])
    meta_data: dict[str, Any] | None = Field(None, examples=[{"match_id": 99}])


class LedgerEntryResponse(BaseModel):
    id: int
    transaction_id: str
    application_id: int
    wallet_id: int
    external_user_id: str
    currency_code: str
    entry_type: str
    amount: int
    balance_after: int
    idempotency_key: str
    reference: str | None
    meta_data: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}