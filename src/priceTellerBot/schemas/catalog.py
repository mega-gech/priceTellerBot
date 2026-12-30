"""Request and response schemas for catalog and location resources."""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Unit = Literal["piece", "kg", "tonne", "bag", "m", "m2", "m3", "litre", "set", "roll", "sheet"]

class ResourceIn(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name_en: str = Field(min_length=1, max_length=160)
    name_am: str = Field(min_length=1, max_length=160)
    is_active: bool = True

class CategoryIn(ResourceIn):
    code: str = Field(min_length=1, max_length=48)
    name_en: str = Field(min_length=1, max_length=120)
    name_am: str = Field(min_length=1, max_length=120)
    description: str | None = None

class MaterialIn(ResourceIn):
    code: str = Field(min_length=1, max_length=64)
    category_id: int = Field(gt=0)
    unit: Unit

class RegionIn(ResourceIn):
    code: str = Field(min_length=1, max_length=48)
    name_en: str = Field(min_length=1, max_length=120)
    name_am: str = Field(min_length=1, max_length=120)

class CityIn(RegionIn):
    region_id: int = Field(gt=0)

class MarketIn(RegionIn):
    city_id: int = Field(gt=0)

class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name_en: str
    name_am: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

class CategoryOut(ResourceOut):
    description: str | None

class MaterialOut(ResourceOut):
    category_id: int
    unit: Unit

class RegionOut(ResourceOut): pass
class CityOut(ResourceOut): region_id: int
class MarketOut(ResourceOut): city_id: int

class Page(BaseModel):
    items: list[dict]
    total: int
    page: int
    page_size: int
