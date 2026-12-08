from datetime import datetime
from pydantic import BaseModel, Field


class ApplicationCurrencyOut(BaseModel):
    currency_code: str
    is_active: bool

    model_config = {"from_attributes": True}


class ApplicationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, examples=["Respawn Nation Web"])
    user_group_id: int | None = Field(None, examples=[1])
    currency_codes: list[str] = Field(default_factory=list, examples=[["RES"]])


class ApplicationResponse(BaseModel):
    id: int
    client_id: str
    user_group_id: int | None
    name: str
    api_key: str
    is_active: bool
    created_at: datetime
    currency_links: list[ApplicationCurrencyOut] = []

    model_config = {"from_attributes": True}


class ApplicationCreatedResponse(ApplicationResponse):
    api_secret: str