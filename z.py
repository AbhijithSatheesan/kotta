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

2. Create app/services/__init__.py and app/services/wallet.py

Create an empty app/services/__init__.py file, then add app/services/wallet.py. Both your wallet endpoints and your upcoming ledger transaction service will reuse these functions:
Python

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.end_user import EndUser
from app.models.ledger_entry import LedgerEntry
from app.models.wallet import Wallet
from app.schemas.wallet import UserWalletsResponse, WalletResponse


def compute_balance(db: Session, wallet: Wallet) -> int:
    """Calculates live balance: base_amount + sum of ledger entries after last checkpoint."""
    query = db.query(func.coalesce(func.sum(LedgerEntry.amount), 0)).filter(
        LedgerEntry.wallet_id == wallet.id
    )
    if wallet.last_checkpoint_entry_id is not None:
        query = query.filter(LedgerEntry.id > wallet.last_checkpoint_entry_id)

    uncheckpointed_sum = query.scalar() or 0
    return wallet.base_amount + int(uncheckpointed_sum)


def verify_currency_allowed(current_app: Application, currency_code: str) -> str:
    """Ensures the application has a user group and permission to use the currency."""
    if current_app.user_group_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Application is not linked to a user group",
        )

    clean_code = currency_code.upper().strip()
    link = next(
        (item for item in current_app.currency_links if item.currency_code == clean_code),
        None,
    )
    if not link:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Currency '{clean_code}' is not enabled for this application",
        )
    if not link.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Currency '{clean_code}' is suspended for this application",
        )

    return clean_code