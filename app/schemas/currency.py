from pydantic import BaseModel, Field


class CurrencyCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=10, examples=["RES"])
    name: str = Field(..., min_length=2, max_length=50, examples=["Res Coin"])
    symbol: str | None = Field(None, max_length=10, examples=["RC"])
    decimals: int = Field(default=2, ge=0, le=8)


class CurrencyOut(BaseModel):
    code: str
    name: str
    symbol: str | None
    decimals: int
    client_id: str | None
    is_active: bool

    model_config = {"from_attributes": True}