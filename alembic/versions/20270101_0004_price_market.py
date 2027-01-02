"""Link prices to the normalized city/market hierarchy."""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "20270101_0004"
down_revision: Union[str, None] = "20261228_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column("prices", sa.Column("market_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_prices_market_id_markets", "prices", "markets", ["market_id"], ["id"], ondelete="RESTRICT")
    op.create_index("ix_prices_market_id", "prices", ["market_id"])

def downgrade() -> None:
    op.drop_index("ix_prices_market_id", table_name="prices")
    op.drop_constraint("fk_prices_market_id_markets", "prices", type_="foreignkey")
    op.drop_column("prices", "market_id")
