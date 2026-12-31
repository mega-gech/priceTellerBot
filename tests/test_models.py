from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from priceTellerBot.models import (
    AdminAuditLog,
    Location,
    Material,
    MaterialCategory,
    PriceHistory,
    User,
)
from priceTellerBot.services.prices import create_price, update_price


def catalog(session, *, is_admin: bool = True):
    admin = User(display_name="Price Admin", email="admin@example.test", is_admin=is_admin)
    category = MaterialCategory(code="cement", name_en="Cement", name_am="ሲሚንቶ")
    location = Location(code="addis", name_en="Addis Ababa", name_am="አዲስ አበባ", region="Addis Ababa")
    material = Material(
        category=category,
        code="cement-50kg",
        name_en="Cement, 50 kg bag",
        name_am="ሲሚንቶ 50 ኪ.ግ",
        unit="bag",
    )
    session.add_all([admin, category, location, material])
    session.flush()
    return admin, category, location, material


def test_catalog_and_admin_relationships(session):
    admin, category, location, material = catalog(session)
    price = create_price(
        session,
        material_id=material.id,
        location_id=location.id,
        entered_by=admin,
        amount=Decimal("1250.75"),
        unit=material.unit,
        effective_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    session.add(AdminAuditLog(actor=admin, action="price.create", entity_type="price", entity_id=str(price.id), details={"currency": "ETB"}))
    session.commit()

    assert material.category is category
    assert category.materials == [material]
    assert price.material is material
    assert price.location is location
    assert price.entered_by is admin
    assert admin.audit_logs[0].entity_id == str(price.id)
    assert isinstance(price.amount, Decimal)
    assert price.amount == Decimal("1250.75")
    assert price.currency == "ETB"
    assert price.history[0].change_type == "created"
    assert price.history[0].new_amount == Decimal("1250.75")


def test_price_update_appends_old_and_new_snapshot(session):
    admin, _category, location, material = catalog(session)
    price = create_price(
        session,
        material_id=material.id,
        location_id=location.id,
        entered_by=admin,
        amount=Decimal("1200.00"),
        unit="bag",
        effective_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    update_price(
        session,
        price,
        changed_by=admin,
        amount=Decimal("1275.50"),
        effective_from=datetime(2026, 2, 1, tzinfo=timezone.utc),
        note="Supplier price update",
    )
    session.commit()

    assert price.amount == Decimal("1275.50")
    assert len(price.history) == 2
    update_event = price.history[1]
    assert update_event.old_amount == Decimal("1200.00")
    assert update_event.new_amount == Decimal("1275.50")
    assert update_event.note == "Supplier price update"


def test_inactive_non_admin_cannot_create_a_price(session):
    user, _category, location, material = catalog(session, is_admin=False)

    with pytest.raises(ValueError, match="active administrator"):
        create_price(
            session,
            material_id=material.id,
            location_id=location.id,
            entered_by=user,
            amount=Decimal("100.00"),
            unit="bag",
            effective_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )


def test_material_code_is_unique(session):
    _admin, category, _location, _material = catalog(session)
    session.add(Material(category=category, code="cement-50kg", name_en="Duplicate", unit="bag"))

    with pytest.raises(IntegrityError):
        session.flush()


def test_history_has_explicit_price_and_actor_relationships(session):
    admin, _category, location, material = catalog(session)
    price = create_price(
        session,
        material_id=material.id,
        location_id=location.id,
        entered_by=admin,
        amount=Decimal("999.00"),
        unit="bag",
        effective_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    history = session.query(PriceHistory).filter_by(price_id=price.id).one()

    assert history.price is price
    assert history.changed_by is admin
    assert admin.price_history_entries == [history]
