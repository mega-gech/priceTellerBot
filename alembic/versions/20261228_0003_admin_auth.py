"""Add password hashes and roles to users for administrator authentication."""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "20261228_0003"
down_revision: Union[str, None] = "20261228_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column("users", sa.Column("password_hash", sa.String(length=512), nullable=True))
    op.add_column("users", sa.Column("role", sa.String(length=32), server_default="customer", nullable=False))
    op.execute("UPDATE users SET role = CASE WHEN is_admin THEN 'admin' ELSE 'customer' END")
    op.create_check_constraint("user_role_allowed", "users", "role IN ('super_admin', 'admin', 'market_reporter', 'customer')")

def downgrade() -> None:
    op.drop_constraint("ck_users_user_role_allowed", "users", type_="check")
    op.drop_column("users", "role")
    op.drop_column("users", "password_hash")
