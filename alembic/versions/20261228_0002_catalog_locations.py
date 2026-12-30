"""Add active flags and hierarchical Ethiopian regions, cities, and markets."""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "20261228_0002"
down_revision: Union[str, None] = "20261228_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column("material_categories", sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False))
    op.add_column("materials", sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False))
    for table, parent, parent_table in (("regions", None, None), ("cities", "region_id", "regions"), ("markets", "city_id", "cities")):
        cols = [sa.Column("id", sa.Integer(), primary_key=True), sa.Column("code", sa.String(48), nullable=False), sa.Column("name_en", sa.String(120), nullable=False), sa.Column("name_am", sa.String(120), nullable=False), sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]
        if parent:
            cols.insert(1, sa.Column(parent, sa.Integer(), sa.ForeignKey(f"{parent_table}.id", ondelete="RESTRICT"), nullable=False))
            parent_label = "region" if table == "cities" else "city"
            op.create_table(table, *cols, sa.UniqueConstraint(parent, "code", name=f"uq_{table}_{parent_label}_code"), sa.UniqueConstraint(parent, "name_en", name=f"uq_{table}_{parent_label}_name_en"))
        else:
            op.create_table(table, *cols, sa.UniqueConstraint("code", name="uq_regions_code"), sa.UniqueConstraint("name_en", name="uq_regions_name_en"))

def downgrade() -> None:
    op.drop_table("markets"); op.drop_table("cities"); op.drop_table("regions")
    op.drop_column("materials", "is_active"); op.drop_column("material_categories", "is_active")
