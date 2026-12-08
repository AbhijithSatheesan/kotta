from datetime import datetime
from pydantic import BaseModel


class WalletResponse(BaseModel):
    id: int
    external_user_id: str
    currency_code: str
    balance: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserWalletsResponse(BaseModel):
    external_user_id: str
    is_active: bool
    wallets: list[WalletResponse]