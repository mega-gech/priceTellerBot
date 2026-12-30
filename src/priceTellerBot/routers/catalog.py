"""HTTP endpoints for categories, materials, regions, cities, and markets."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from priceTellerBot.db import get_db
from priceTellerBot.models import MaterialCategory, Material, Region, City, Market
from priceTellerBot.schemas.catalog import CategoryIn, CategoryOut, MaterialIn, MaterialOut, RegionIn, RegionOut, CityIn, CityOut, MarketIn, MarketOut
from priceTellerBot.services.catalog import listing, get_one, save
from priceTellerBot.dependencies.auth import require_admin

router = APIRouter(tags=["catalog and locations"], dependencies=[Depends(require_admin)])

def _list(db, model, active, page, page_size, field=None, parent_id=None):
    return listing(db, model, page=page, page_size=page_size, active=active, parent_field=field, parent_id=parent_id)

def _endpoints(path: str, model, schema, out, parent_field=None):
    @router.post(path, response_model=out, status_code=201, name=f"create_{path.strip('/').replace('/', '_')}")
    def create(payload: schema, db: Session = Depends(get_db)):
        return save(db, model, payload.model_dump())
    @router.get(path, name=f"list_{path.strip('/').replace('/', '_')}")
    def list_records(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), active: bool | None = None, parent_id: int | None = Query(None, ge=1), db: Session = Depends(get_db)):
        return _list(db, model, active, page, page_size, parent_field, parent_id)
    @router.get(path + "/{item_id}", response_model=out, name=f"read_{path.strip('/').replace('/', '_')}")
    def read(item_id: int, db: Session = Depends(get_db)):
        return get_one(db, model, item_id)
    @router.put(path + "/{item_id}", response_model=out, name=f"update_{path.strip('/').replace('/', '_')}")
    def update(item_id: int, payload: schema, db: Session = Depends(get_db)):
        return save(db, model, payload.model_dump(), get_one(db, model, item_id))
    @router.patch(path + "/{item_id}/activation", response_model=out, name=f"set_{path.strip('/').replace('/', '_')}_activation")
    def activation(item_id: int, is_active: bool = Query(...), db: Session = Depends(get_db)):
        row = get_one(db, model, item_id)
        return save(db, model, {"is_active": is_active}, row)

_endpoints("/categories", MaterialCategory, CategoryIn, CategoryOut)
_endpoints("/materials", Material, MaterialIn, MaterialOut)
_endpoints("/regions", Region, RegionIn, RegionOut)
_endpoints("/cities", City, CityIn, CityOut, City.region_id)
_endpoints("/markets", Market, MarketIn, MarketOut, Market.city_id)
