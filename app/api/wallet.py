from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_application
from app.core.database import get_db
from app.models.application import Application
from app.models.end_user import EndUser
from app.models.wallet import Wallet
from app.schemas.wallet import UserWalletsResponse, WalletResponse
from app.services.wallet import compute_balance, get_user_wallets, verify_currency_allowed

router = APIRouter(prefix="/wallets", tags=["Wallets"])


@router.get("/{external_user_id}", response_model=UserWalletsResponse)
def read_user_wallets(
    external_user_id: str,
    db: Session = Depends(get_db),
    current_app: Application = Depends(get_current_application),
):
    return get_user_wallets(db, current_app, external_user_id)


@router.get("/{external_user_id}/{currency_code}", response_model=WalletResponse)
def read_single_wallet(
    external_user_id: str,
    currency_code: str,
    db: Session = Depends(get_db),
    current_app: Application = Depends(get_current_application),
):
    clean_code = verify_currency_allowed(current_app, currency_code)
    clean_id = external_user_id.strip()

    end_user = (
        db.query(EndUser)
        .filter(
            EndUser.client_id == current_app.client_id,
            EndUser.external_id == clean_id,
        )
        .first()
    )
    if not end_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User '{clean_id}' not found",
        )

    wallet = (
        db.query(Wallet)
        .filter(
            Wallet.end_user_id == end_user.id,
            Wallet.currency_code == clean_code,
        )
        .first()
    )
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wallet for currency '{clean_code}' not found",
        )

    return WalletResponse(
        id=wallet.id,
        external_user_id=end_user.external_id,
        currency_code=wallet.currency_code,
        balance=compute_balance(db, wallet),
        is_active=wallet.is_active,
        created_at=wallet.created_at,
    )