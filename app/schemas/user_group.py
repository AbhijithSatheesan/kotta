from datetime import datetime
from pydantic import BaseModel, Field


class UserGroupCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, examples=["Tournament Players"])
    description: str | None = Field(
        None,
        max_length=255,
        examples=["Default group for registered players"],
    )


class UserGroupResponse(BaseModel):
    id: int
    client_id: str
    name: str
    description: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}