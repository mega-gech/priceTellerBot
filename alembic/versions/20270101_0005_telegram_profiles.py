"""Persist Telegram IDs and language preferences."""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "20270101_0005"
down_revision: Union[str, None] = "20270101_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table(
        "telegram_user_profiles",
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=False),
        sa.Column("language", sa.String(length=2), server_default="en", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("language IN ('en', 'am')", name="ck_telegram_user_profiles_telegram_language_allowed"),
        sa.PrimaryKeyConstraint("telegram_user_id", name="pk_telegram_user_profiles"),
    )

def downgrade() -> None:
    op.drop_table("telegram_user_profiles")
