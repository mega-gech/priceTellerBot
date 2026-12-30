"""Shared SQLAlchemy operations for administrative catalog resources."""
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi import HTTPException

def listing(db: Session, model, *, page: int, page_size: int, active: bool | None, parent_field=None, parent_id: int | None=None):
    stmt = select(model)
    count_stmt = select(func.count()).select_from(model)
    if active is not None:
        stmt = stmt.where(model.is_active == active); count_stmt = count_stmt.where(model.is_active == active)
    if parent_field is not None and parent_id is not None:
        stmt = stmt.where(parent_field == parent_id); count_stmt = count_stmt.where(parent_field == parent_id)
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(model.id).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": rows, "total": total, "page": page, "page_size": page_size}

def get_one(db: Session, model, item_id: int):
    row = db.get(model, item_id)
    if row is None: raise HTTPException(404, detail={"code":"not_found", "message":"Record not found"})
    return row

def save(db: Session, model, data: dict, row=None):
    row = row or model()
    for key, value in data.items(): setattr(row, key, value)
    db.add(row)
    try:
        db.commit(); db.refresh(row)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, detail={"code":"duplicate_or_invalid_reference", "message":"A duplicate record or invalid parent reference was supplied"}) from exc
    return row
