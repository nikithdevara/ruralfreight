"""Convert route_plans and cost_allocations monetary columns to integer paise

Revision ID: 20261128_0006
Revises: 20261128_0005
Create Date: 2026-11-28 03:25:00
"""

import sqlalchemy as sa
from alembic import op

revision = "20261128_0006"
down_revision = "20261128_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "route_plans",
        sa.Column("total_pooled_cost_paise", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "cost_allocations",
        sa.Column("allocated_cost_paise", sa.BigInteger(), nullable=True),
    )

    op.execute(
        "UPDATE route_plans "
        "SET total_pooled_cost_paise = ROUND((estimated_total_cost_inr * 100.0)::numeric)::bigint"
    )
    op.execute(
        "UPDATE cost_allocations "
        "SET allocated_cost_paise = ROUND((allocated_cost_inr * 100.0)::numeric)::bigint"
    )

    op.alter_column("route_plans", "total_pooled_cost_paise", nullable=False)
    op.alter_column("cost_allocations", "allocated_cost_paise", nullable=False)

    op.drop_column("route_plans", "estimated_total_cost_inr")
    op.drop_column("cost_allocations", "allocated_cost_inr")


def downgrade() -> None:
    op.add_column(
        "route_plans",
        sa.Column("estimated_total_cost_inr", sa.Float(), nullable=True),
    )
    op.add_column(
        "cost_allocations",
        sa.Column("allocated_cost_inr", sa.Float(), nullable=True),
    )

    op.execute(
        "UPDATE route_plans "
        "SET estimated_total_cost_inr = total_pooled_cost_paise / 100.0"
    )
    op.execute(
        "UPDATE cost_allocations "
        "SET allocated_cost_inr = allocated_cost_paise / 100.0"
    )

    op.alter_column("route_plans", "estimated_total_cost_inr", nullable=False)
    op.alter_column("cost_allocations", "allocated_cost_inr", nullable=False)

    op.drop_column("route_plans", "total_pooled_cost_paise")
    op.drop_column("cost_allocations", "allocated_cost_paise")
