from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_client
from app.core.database import get_db
from app.core.security import generate_api_credentials
from app.models.application import Application, ApplicationCurrency
from app.models.client import Client
from app.models.currency import Currency
from app.models.user_group import UserGroup
from app.schemas.application import (
    ApplicationCreate,
    ApplicationCreatedResponse,
    ApplicationResponse,
)

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.post("", response_model=ApplicationCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client),
):
    clean_name = payload.name.strip()

    # 1. Validate UserGroup (if provided) belongs to this client and is active
    if payload.user_group_id is not None:
        group = (
            db.query(UserGroup)
            .filter(
                UserGroup.id == payload.user_group_id,
                UserGroup.client_id == current_client.id,
            )
            .first()
        )
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User group not found",
            )
        if not group.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot link a suspended user group",
            )

    # 2. Validate Currencies belong to this client (or are global) and are active
    unique_codes = list({code.upper().strip() for code in payload.currency_codes if code.strip()})
    if unique_codes:
        valid_currencies = (
            db.query(Currency)
            .filter(
                Currency.code.in_(unique_codes),
                Currency.is_active.is_(True),
                or_(
                    Currency.client_id == current_client.id,
                    Currency.client_id.is_(None),
                ),
            )
            .all()
        )
        if len(valid_currencies) != len(unique_codes):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more currency codes are invalid, suspended, or unauthorized",
            )

    # 3. Generate API credentials and create Application
    api_key, raw_secret, hashed_secret = generate_api_credentials()

    new_app = Application(
        client_id=current_client.id,
        user_group_id=payload.user_group_id,
        name=clean_name,
        api_key=api_key,
        hashed_api_secret=hashed_secret,
        is_active=True,
    )
    db.add(new_app)
    db.flush()  # Populate new_app.id before creating currency links

    for code in unique_codes:
        db.add(
            ApplicationCurrency(
                application_id=new_app.id,
                currency_code=code,
                is_active=True,
            )
        )

    db.commit()
    db.refresh(new_app)

    return ApplicationCreatedResponse(
        id=new_app.id,
        client_id=new_app.client_id,
        user_group_id=new_app.user_group_id,
        name=new_app.name,
        api_key=new_app.api_key,
        api_secret=raw_secret,
        is_active=new_app.is_active,
        created_at=new_app.created_at,
        currency_links=new_app.currency_links,
    )


@router.get("", response_model=list[ApplicationResponse])
def list_applications(
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client),
):
    return (
        db.query(Application)
        .filter(Application.client_id == current_client.id)
        .all()
    )


@router.patch("/{app_id}/suspend", response_model=ApplicationResponse)
def suspend_application(
    app_id: int,
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client),
):
    app_obj = (
        db.query(Application)
        .filter(
            Application.id == app_id,
            Application.client_id == current_client.id,
        )
        .first()
    )
    if not app_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found",
        )

    app_obj.is_active = False
    db.commit()
    db.refresh(app_obj)
    return app_obj


@router.patch("/{app_id}/currencies/{currency_code}/suspend", response_model=ApplicationResponse)
def suspend_application_currency(
    app_id: int,
    currency_code: str,
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client),
):
    app_obj = (
        db.query(Application)
        .filter(
            Application.id == app_id,
            Application.client_id == current_client.id,
        )
        .first()
    )
    if not app_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found",
        )

    link = (
        db.query(ApplicationCurrency)
        .filter(
            ApplicationCurrency.application_id == app_obj.id,
            ApplicationCurrency.currency_code == currency_code.upper().strip(),
        )
        .first()
    )
    if not link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Currency is not linked to this application",
        )

    link.is_active = False
    db.commit()
    db.refresh(app_obj)
    return app_obj




@router.post("/{app_id}/rotate-secret", response_model = ApplicationCreatedResponse)
def rotate_application_secret(
    app_id: int,
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client)
):
    app_obj = (
        db.query(Application).filter(Application.id == app_id, Application.client_id == current_client.id).first()
    )

    if not app_obj:
        raise HTTPException( status_code = status.HTTP_404_NOT_FOUND, detail = "Application not found")

    if not app_obj.is_active:
        raise HTTPException( status_code = status.HTTP_400_BAD_REQUEST, detail = "Application is suspended")

    _, raw_secret, hashed_secret = generate_api_credentials()
    app_obj.hashed_api_secret = hashed_secret
    db.commit()
    db.refresh(app_obj)

    return ApplicationCreatedResponse(
        id = app_obj.id,
        client_id = app_obj.client_id,
        user_group_id = app_obj.user_group_id,
        name = app_obj.name,
        api_key = app_obj.api_key,
        api_secret = raw_secret,
        is_active = app_obj.is_active,
        created_at = app_obj.created_at,
        currency_links = app_obj.currency_links
    )