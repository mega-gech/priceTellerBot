"""Relational models for manually maintained construction material prices."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    BigInteger,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from priceTellerBot.db import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class User(TimestampMixin, Base):
    """A person who can administer prices; chat identity can be added later."""

    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("email", name="uq_users_email"), CheckConstraint("role IN ('super_admin', 'admin', 'market_reporter', 'customer')", name="user_role_allowed"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320))
    password_hash: Mapped[str | None] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="customer", server_default="customer")
    preferred_language: Mapped[str] = mapped_column(String(2), nullable=False, default="en", server_default="en")
    is_admin: Mapped[bool] = mapped_column(nullable=False, default=False, server_default="false")
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")

    entered_prices: Mapped[list["Price"]] = relationship(back_populates="entered_by")
    price_history_entries: Mapped[list["PriceHistory"]] = relationship(back_populates="changed_by")
    audit_logs: Mapped[list["AdminAuditLog"]] = relationship(back_populates="actor")


class TelegramUserProfile(TimestampMixin, Base):
    """Telegram identity and language preference, independent of web accounts."""
    __tablename__ = "telegram_user_profiles"
    __table_args__ = (CheckConstraint("language IN ('en', 'am')", name="telegram_language_allowed"),)

    telegram_user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    language: Mapped[str] = mapped_column(String(2), nullable=False, default="en", server_default="en")


class MaterialCategory(TimestampMixin, Base):
    """Bilingual grouping for materials, such as cement or steel."""

    __tablename__ = "material_categories"
    __table_args__ = (UniqueConstraint("code", name="uq_material_categories_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_am: Mapped[str | None] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    materials: Mapped[list["Material"]] = relationship(back_populates="category")


class Location(TimestampMixin, Base):
    """A market/city where a material price applies."""

    __tablename__ = "locations"
    __table_args__ = (UniqueConstraint("code", name="uq_locations_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_am: Mapped[str | None] = mapped_column(String(120))
    region: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    prices: Mapped[list["Price"]] = relationship(back_populates="location")


class Material(TimestampMixin, Base):
    """A catalog item with a stable code and a canonical unit of measure."""

    __tablename__ = "materials"
    __table_args__ = (
        UniqueConstraint("code", name="uq_materials_code"),
        CheckConstraint("length(unit) > 0", name="unit_not_empty"),
        Index("ix_materials_category_id", "category_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("material_categories.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_am: Mapped[str | None] = mapped_column(String(160))
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    category: Mapped[MaterialCategory] = relationship(back_populates="materials")
    prices: Mapped[list["Price"]] = relationship(back_populates="material")


class Region(TimestampMixin, Base):
    """An Ethiopian administrative region."""
    __tablename__ = "regions"
    __table_args__ = (UniqueConstraint("code", name="uq_regions_code"), UniqueConstraint("name_en", name="uq_regions_name_en"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_am: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    cities: Mapped[list["City"]] = relationship(back_populates="region")


class City(TimestampMixin, Base):
    """A city belonging to a region."""
    __tablename__ = "cities"
    __table_args__ = (UniqueConstraint("region_id", "code", name="uq_cities_region_code"), UniqueConstraint("region_id", "name_en", name="uq_cities_region_name_en"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_am: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    region: Mapped[Region] = relationship(back_populates="cities")
    markets: Mapped[list["Market"]] = relationship(back_populates="city")


class Market(TimestampMixin, Base):
    """A construction materials market within a city."""
    __tablename__ = "markets"
    __table_args__ = (UniqueConstraint("city_id", "code", name="uq_markets_city_code"), UniqueConstraint("city_id", "name_en", name="uq_markets_city_name_en"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_am: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    city: Mapped[City] = relationship(back_populates="markets")


class Price(TimestampMixin, Base):
    """Latest entered price for one material/location/currency combination."""

    __tablename__ = "prices"
    __table_args__ = (
        UniqueConstraint("material_id", "location_id", "currency", name="uq_prices_material_location_currency"),
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint("length(currency) = 3", name="currency_iso_code_length"),
        CheckConstraint("effective_to IS NULL OR effective_to > effective_from", name="effective_window_valid"),
        Index("ix_prices_location_id", "location_id"),
        Index("ix_prices_market_id", "market_id"),
        Index("ix_prices_entered_by_id", "entered_by_id"),
        Index("ix_prices_effective_from", "effective_from"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id", ondelete="RESTRICT"), nullable=False)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id", ondelete="RESTRICT"), nullable=False)
    # Optional normalized market hierarchy link. ``location_id`` remains for
    # compatibility with existing deployments and legacy location records.
    market_id: Mapped[int | None] = mapped_column(ForeignKey("markets.id", ondelete="RESTRICT"))
    entered_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="ETB", server_default="ETB")
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    material: Mapped[Material] = relationship(back_populates="prices")
    location: Mapped[Location] = relationship(back_populates="prices")
    market: Mapped[Market | None] = relationship()
    entered_by: Mapped[User] = relationship(back_populates="entered_prices")
    history: Mapped[list["PriceHistory"]] = relationship(
        back_populates="price",
        order_by=lambda: (PriceHistory.recorded_at, PriceHistory.id),
    )

    @property
    def stale(self) -> bool:
        """A price is stale after 30 days from its effective date (UTC)."""
        from datetime import datetime, timedelta, timezone
        effective = self.effective_from
        if effective.tzinfo is None:
            effective = effective.replace(tzinfo=timezone.utc)
        return effective < datetime.now(timezone.utc) - timedelta(days=30)


class PriceHistory(Base):
    """Append-only snapshots of each price entry or change."""

    __tablename__ = "price_history"
    __table_args__ = (
        CheckConstraint("old_amount IS NULL OR old_amount > 0", name="old_amount_positive"),
        CheckConstraint("new_amount IS NULL OR new_amount > 0", name="new_amount_positive"),
        Index("ix_price_history_price_id_recorded_at", "price_id", "recorded_at"),
        Index("ix_price_history_changed_by_id", "changed_by_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    price_id: Mapped[int] = mapped_column(ForeignKey("prices.id", ondelete="RESTRICT"), nullable=False)
    changed_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    change_type: Mapped[str] = mapped_column(String(24), nullable=False)
    old_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    new_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    old_currency: Mapped[str | None] = mapped_column(String(3))
    new_currency: Mapped[str | None] = mapped_column(String(3))
    old_unit: Mapped[str | None] = mapped_column(String(32))
    new_unit: Mapped[str | None] = mapped_column(String(32))
    old_effective_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    new_effective_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    old_effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    new_effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    price: Mapped[Price] = relationship(back_populates="history")
    changed_by: Mapped[User] = relationship(back_populates="price_history_entries")


class AdminAuditLog(Base):
    """Administrative action log with a structured, portable JSON payload."""

    __tablename__ = "admin_audit_logs"
    __table_args__ = (
        Index("ix_admin_audit_logs_actor_id_created_at", "actor_id", "created_at"),
        Index("ix_admin_audit_logs_entity_type_entity_id", "entity_type", "entity_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    actor: Mapped[User] = relationship(back_populates="audit_logs")
