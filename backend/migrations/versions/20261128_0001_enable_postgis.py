"""Enable PostGIS extension baseline

Revision ID: 20261128_0001
Revises:
Create Date: 2026-11-28 02:25:00
"""

from alembic import op

revision = "20261128_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")


def downgrade() -> None:
    pass
