"""Initial relational schema for users, materials, locations, and prices."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261228_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("preferred_language", sa.String(length=2), server_default="en", nullable=False),
        sa.Column("is_admin", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_table(
        "material_categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=48), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_am", sa.String(length=120), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_material_categories"),
        sa.UniqueConstraint("code", name="uq_material_categories_code"),
    )
    op.create_table(
        "locations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=48), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_am", sa.String(length=120), nullable=True),
        sa.Column("region", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_locations"),
        sa.UniqueConstraint("code", name="uq_locations_code"),
    )
    op.create_table(
        "materials",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name_en", sa.String(length=160), nullable=False),
        sa.Column("name_am", sa.String(length=160), nullable=True),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("length(unit) > 0", name="ck_materials_unit_not_empty"),
        sa.ForeignKeyConstraint(["category_id"], ["material_categories.id"], name="fk_materials_category_id_material_categories", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_materials"),
        sa.UniqueConstraint("code", name="uq_materials_code"),
    )
    op.create_index("ix_materials_category_id", "materials", ["category_id"])
    op.create_table(
        "prices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("material_id", sa.Integer(), nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("entered_by_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default="ETB", nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_prices_amount_positive"),
        sa.CheckConstraint("length(currency) = 3", name="ck_prices_currency_iso_code_length"),
        sa.CheckConstraint("effective_to IS NULL OR effective_to > effective_from", name="ck_prices_effective_window_valid"),
        sa.ForeignKeyConstraint(["entered_by_id"], ["users.id"], name="fk_prices_entered_by_id_users", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], name="fk_prices_location_id_locations", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["material_id"], ["materials.id"], name="fk_prices_material_id_materials", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_prices"),
        sa.UniqueConstraint("material_id", "location_id", "currency", name="uq_prices_material_location_currency"),
    )
    op.create_index("ix_prices_location_id", "prices", ["location_id"])
    op.create_index("ix_prices_entered_by_id", "prices", ["entered_by_id"])
    op.create_index("ix_prices_effective_from", "prices", ["effective_from"])
    op.create_table(
        "price_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("price_id", sa.Integer(), nullable=False),
        sa.Column("changed_by_id", sa.Integer(), nullable=False),
        sa.Column("change_type", sa.String(length=24), nullable=False),
        sa.Column("old_amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("new_amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("old_currency", sa.String(length=3), nullable=True),
        sa.Column("new_currency", sa.String(length=3), nullable=True),
        sa.Column("old_unit", sa.String(length=32), nullable=True),
        sa.Column("new_unit", sa.String(length=32), nullable=True),
        sa.Column("old_effective_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("new_effective_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("old_effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("new_effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("old_amount IS NULL OR old_amount > 0", name="ck_price_history_old_amount_positive"),
        sa.CheckConstraint("new_amount IS NULL OR new_amount > 0", name="ck_price_history_new_amount_positive"),
        sa.ForeignKeyConstraint(["changed_by_id"], ["users.id"], name="fk_price_history_changed_by_id_users", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["price_id"], ["prices.id"], name="fk_price_history_price_id_prices", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_price_history"),
    )
    op.create_index("ix_price_history_price_id_recorded_at", "price_history", ["price_id", "recorded_at"])
    op.create_index("ix_price_history_changed_by_id", "price_history", ["changed_by_id"])
    op.create_table(
        "admin_audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_admin_audit_logs_actor_id_users", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_admin_audit_logs"),
    )
    op.create_index("ix_admin_audit_logs_actor_id_created_at", "admin_audit_logs", ["actor_id", "created_at"])
    op.create_index("ix_admin_audit_logs_entity_type_entity_id", "admin_audit_logs", ["entity_type", "entity_id"])


def downgrade() -> None:
    op.drop_index("ix_admin_audit_logs_entity_type_entity_id", table_name="admin_audit_logs")
    op.drop_index("ix_admin_audit_logs_actor_id_created_at", table_name="admin_audit_logs")
    op.drop_table("admin_audit_logs")
    op.drop_index("ix_price_history_changed_by_id", table_name="price_history")
    op.drop_index("ix_price_history_price_id_recorded_at", table_name="price_history")
    op.drop_table("price_history")
    op.drop_index("ix_prices_effective_from", table_name="prices")
    op.drop_index("ix_prices_entered_by_id", table_name="prices")
    op.drop_index("ix_prices_location_id", table_name="prices")
    op.drop_table("prices")
    op.drop_index("ix_materials_category_id", table_name="materials")
    op.drop_table("materials")
    op.drop_table("locations")
    op.drop_table("material_categories")
    op.drop_table("users")
