from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.end_user import EndUser
from app.models.ledger_entry import LedgerEntry
from app.models.wallet import Wallet
from app.schemas.wallet import UserWalletsResponse, WalletResponse


def compute_balance(db: Session, wallet: Wallet) -> int:
    # 1. Ask the database to add up all `amount` values for this wallet
    query = db.query(func.sum(LedgerEntry.amount)).filter(
        LedgerEntry.wallet_id == wallet.id
    )

    # 2. If we already saved a checkpoint earlier, only add entries created AFTER it
    if wallet.last_checkpoint_entry_id is not None:
        query = query.filter(LedgerEntry.id > wallet.last_checkpoint_entry_id)

    # 3. Run the query and get the single number (or 0 if the wallet has no entries yet)
    total_entries = query.scalar() or 0

    return wallet.base_amount + int(total_entries)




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


def get_or_create_end_user(
    db: Session,
    current_app: Application,
    external_user_id: str,
) -> EndUser:
    """Fetches an EndUser by external_id or creates one under the app's UserGroup."""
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
        end_user = EndUser(
            client_id=current_app.client_id,
            user_group_id=current_app.user_group_id,
            external_id=clean_id,
            is_active=True,
        )
        db.add(end_user)
        db.flush()  # Assigns end_user.id without committing yet
        return end_user

    if not end_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="End user is suspended",
        )
    if end_user.user_group_id != current_app.user_group_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="End user belongs to a different user group",
        )

    return end_user


def get_or_create_wallet(
    db: Session,
    current_app: Application,
    external_user_id: str,
    currency_code: str,
    lock: bool = False,
) -> tuple[EndUser, Wallet]:
    """Validates currency, then gets or creates both EndUser and Wallet."""
    clean_code = verify_currency_allowed(current_app, currency_code)
    end_user = get_or_create_end_user(db, current_app, external_user_id)

    query = db.query(Wallet).filter(
        Wallet.end_user_id == end_user.id,
        Wallet.currency_code == clean_code,
    )
    if lock:
        query = query.with_for_update()

    wallet = query.first()
    if not wallet:
        wallet = Wallet(
            client_id=current_app.client_id,
            end_user_id=end_user.id,
            currency_code=clean_code,
            base_amount=0,
            is_active=True,
        )
        db.add(wallet)
        db.flush()
    elif not wallet.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Wallet is suspended",
        )

    return end_user, wallet


def get_user_wallets(
    db: Session,
    current_app: Application,
    external_user_id: str,
) -> UserWalletsResponse:
    """Returns all wallets and live balances for an existing external user."""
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
    if end_user.user_group_id != current_app.user_group_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="End user belongs to a different user group",
        )

    wallet_items = [
        WalletResponse(
            id=w.id,
            external_user_id=end_user.external_id,
            currency_code=w.currency_code,
            balance=compute_balance(db, w),
            is_active=w.is_active,
            created_at=w.created_at,
        )
        for w in end_user.wallets
    ]

    return UserWalletsResponse(
        external_user_id=end_user.external_id,
        is_active=end_user.is_active,
        wallets=wallet_items,
    )
