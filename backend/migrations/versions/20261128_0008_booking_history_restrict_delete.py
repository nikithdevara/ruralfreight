"""Change bookings.proposal_id and booking_shipments.shipment_id FKs to RESTRICT

Revision ID: 20261128_0008
Revises: 20261128_0007
Create Date: 2026-11-28 03:50:00
"""

from alembic import op

revision = "20261128_0008"
down_revision = "20261128_0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "fk_bookings_proposal_id_pooling_proposals",
        "bookings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_bookings_proposal_id_pooling_proposals",
        "bookings",
        "pooling_proposals",
        ["proposal_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.drop_constraint(
        "fk_booking_shipments_shipment_id_shipments",
        "booking_shipments",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_booking_shipments_shipment_id_shipments",
        "booking_shipments",
        "shipments",
        ["shipment_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_booking_shipments_shipment_id_shipments",
        "booking_shipments",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_booking_shipments_shipment_id_shipments",
        "booking_shipments",
        "shipments",
        ["shipment_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.drop_constraint(
        "fk_bookings_proposal_id_pooling_proposals",
        "bookings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_bookings_proposal_id_pooling_proposals",
        "bookings",
        "pooling_proposals",
        ["proposal_id"],
        ["id"],
        ondelete="CASCADE",
    )
