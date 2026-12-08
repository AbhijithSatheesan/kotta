from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_client
from app.core.database import get_db
from app.models.client import Client
from app.models.user_group import UserGroup
from app.schemas.user_group import UserGroupCreate, UserGroupResponse

router = APIRouter(prefix="/user-groups", tags=["User Groups"])


@router.post("", response_model=UserGroupResponse, status_code=status.HTTP_201_CREATED)
def create_user_group(
    payload: UserGroupCreate,
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client),
):
    clean_name = payload.name.strip()

    existing = (
        db.query(UserGroup)
        .filter(
            UserGroup.client_id == current_client.id,
            UserGroup.name == clean_name,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User group '{clean_name}' already exists for this client",
        )

    new_group = UserGroup(
        client_id=current_client.id,
        name=clean_name,
        description=payload.description,
        is_active=True,
    )
    db.add(new_group)
    db.commit()
    db.refresh(new_group)
    return new_group


@router.get("", response_model=list[UserGroupResponse])
def list_user_groups(
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client),
):
    return (
        db.query(UserGroup)
        .filter(UserGroup.client_id == current_client.id)
        .all()
    )


@router.patch("/{group_id}/suspend", response_model=UserGroupResponse)
def suspend_user_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_client: Client = Depends(get_current_client),
):
    group = (
        db.query(UserGroup)
        .filter(
            UserGroup.id == group_id,
            UserGroup.client_id == current_client.id,
        )
        .first()
    )
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User group not found",
        )

    group.is_active = False
    db.commit()
    db.refresh(group)
    return group