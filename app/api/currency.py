# app/api/currencies.py
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_client
from app.core.database import get_db
from app.models.client import Client
from app.models.currency import Currency
from app.schemas.currency import CurrencyCreate, CurrencyOut

router = APIRouter(prefix="/currencies", tags=["Currencies"])


@router.post("", response_model=CurrencyOut, status_code=status.HTTP_201_CREATED)
def create_currency(
    payload: CurrencyCreate,
    db: Annotated[Session, Depends(get_db)],
    current_client: Annotated[Client, Depends(get_current_client)],
):
    normalized_code = payload.code.upper().strip()

    existing = db.query(Currency).filter(Currency.code == normalized_code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Currency code '{normalized_code}' is already in use",
        )

    currency = Currency(
        code=normalized_code,
        name=payload.name.strip(),
        symbol=payload.symbol,
        decimals=payload.decimals,
        client_id=current_client.id,
        is_active=True,
    )
    db.add(currency)
    db.commit()
    db.refresh(currency)
    return currency