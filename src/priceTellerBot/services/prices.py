"""Price write operations that retain a before/after history snapshot."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from priceTellerBot.models import Price, PriceHistory, User


def create_price(
    session: Session,
    *,
    material_id: int,
    location_id: int,
    market_id: int | None = None,
    entered_by: User,
    amount: Decimal,
    unit: str,
    effective_from: datetime,
    currency: str = "ETB",
    note: str | None = None,
) -> Price:
    """Create a price and its initial history snapshot in the same transaction."""
    if not (entered_by.is_admin or entered_by.role in {"admin", "super_admin"}) or not entered_by.is_active:
        raise ValueError("Only an active administrator can create prices")
    price = Price(
        material_id=material_id,
        location_id=location_id,
        market_id=market_id,
        entered_by=entered_by,
        amount=amount,
        currency=currency,
        unit=unit,
        effective_from=effective_from,
    )
    session.add(price)
    session.flush()
    session.add(
        PriceHistory(
            price=price,
            changed_by=entered_by,
            change_type="created",
            new_amount=price.amount,
            new_currency=price.currency,
            new_unit=price.unit,
            new_effective_from=price.effective_from,
            new_effective_to=price.effective_to,
            note=note,
        )
    )
    return price


def update_price(
    session: Session,
    price: Price,
    *,
    changed_by: User,
    amount: Decimal,
    effective_from: datetime,
    effective_to: datetime | None = None,
    unit: str | None = None,
    currency: str | None = None,
    market_id: int | None = None,
    note: str | None = None,
) -> Price:
    """Update a current price while appending a complete old/new snapshot.

    Callers own transaction commit/rollback. A row lock serializes concurrent
    updates on PostgreSQL so snapshots cannot race each other.
    """
    if not (changed_by.is_admin or changed_by.role in {"admin", "super_admin"}) or not changed_by.is_active:
        raise ValueError("Only an active administrator can change prices")
    locked_price = session.scalar(
        select(Price)
        .where(Price.id == price.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked_price is None:
        raise ValueError("Price does not exist")
    old = {
        "amount": locked_price.amount,
        "currency": locked_price.currency,
        "unit": locked_price.unit,
        "effective_from": locked_price.effective_from,
        "effective_to": locked_price.effective_to,
    }
    locked_price.amount = amount
    locked_price.currency = currency if currency is not None else old["currency"]
    locked_price.unit = unit if unit is not None else old["unit"]
    locked_price.effective_from = effective_from
    locked_price.effective_to = effective_to
    if market_id is not None:
        locked_price.market_id = market_id
    session.add(
        PriceHistory(
            price=locked_price,
            changed_by=changed_by,
            change_type="updated",
            old_amount=old["amount"],
            new_amount=locked_price.amount,
            old_currency=old["currency"],
            new_currency=locked_price.currency,
            old_unit=old["unit"],
            new_unit=locked_price.unit,
            old_effective_from=old["effective_from"],
            new_effective_from=locked_price.effective_from,
            old_effective_to=old["effective_to"],
            new_effective_to=locked_price.effective_to,
            note=note,
        )
    )
    return locked_price
