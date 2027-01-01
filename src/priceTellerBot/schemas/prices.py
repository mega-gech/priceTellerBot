"""Price management and immutable history API schemas."""
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import AliasPath, BaseModel, ConfigDict, Field

PriceUnit = Literal["piece", "kg", "tonne", "bag", "m", "m2", "m3", "litre", "set", "roll", "sheet"]

class PriceCreate(BaseModel):
    material_id: int = Field(gt=0)
    location_id: int = Field(gt=0, description="Legacy location record; required on every price")
    market_id: int = Field(gt=0, description="Active normalized market; enables city and market filtering")
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="ETB", min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    unit: PriceUnit
    effective_date: datetime
    note: str | None = Field(default=None, max_length=2000)

class PriceUpdate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    unit: PriceUnit | None = None
    effective_date: datetime
    market_id: int | None = Field(default=None, gt=0)
    note: str | None = Field(default=None, max_length=2000)

class PriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: int
    material_id: int
    location_id: int
    market_id: int | None
    amount: Decimal
    currency: str
    unit: PriceUnit
    effective_date: datetime = Field(validation_alias="effective_from")
    material_name_en: str = Field(validation_alias=AliasPath("material", "name_en"))
    location_name_en: str = Field(validation_alias=AliasPath("location", "name_en"))
    market_name_en: str | None = Field(default=None, validation_alias=AliasPath("market", "name_en"))
    city_name_en: str | None = Field(default=None, validation_alias=AliasPath("market", "city", "name_en"))
    entered_by_id: int
    created_at: datetime
    updated_at: datetime
    stale: bool

class PricePage(BaseModel):
    items: list[PriceOut]
    total: int
    page: int
    page_size: int

class PriceHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    price_id: int
    changed_by_id: int
    change_type: str
    old_amount: Decimal | None
    new_amount: Decimal | None
    old_currency: str | None
    new_currency: str | None
    old_unit: str | None
    new_unit: str | None
    old_effective_from: datetime | None
    new_effective_from: datetime | None
    old_effective_to: datetime | None
    new_effective_to: datetime | None
    note: str | None
    recorded_at: datetime
