"""Create bookings, booking_shipments, vehicle_assignments, and notifications tables

Revision ID: 20261128_0007
Revises: 20261128_0006
Create Date: 2026-11-28 03:35:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261128_0007"
down_revision = "20261128_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "bookings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("booking_code", sa.String(length=40), nullable=False),
        sa.Column("proposal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("proposal_version", sa.Integer(), nullable=False),
        sa.Column("route_plan_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transporter_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("total_pooled_cost_paise", sa.BigInteger(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["proposal_id"], ["pooling_proposals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["route_plan_id"], ["route_plans.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["transporter_id"], ["transporter_profiles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bookings")),
    )
    op.create_index(op.f("ix_bookings_booking_code"), "bookings", ["booking_code"], unique=True)
    op.create_index(op.f("ix_bookings_proposal_id"), "bookings", ["proposal_id"])
    op.create_index(op.f("ix_bookings_route_plan_id"), "bookings", ["route_plan_id"])
    op.create_index(op.f("ix_bookings_status"), "bookings", ["status"])
    op.create_index(op.f("ix_bookings_transporter_id"), "bookings", ["transporter_id"])
    op.create_index(
        "uq_active_booking_per_proposal",
        "bookings",
        ["proposal_id"],
        unique=True,
        postgresql_where=sa.text(
            "status IN ('pending_acceptance', 'accepted', 'assigned', 'in_progress')"
        ),
        sqlite_where=sa.text(
            "status IN ('pending_acceptance', 'accepted', 'assigned', 'in_progress')"
        ),
    )

    op.create_table(
        "booking_shipments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("booking_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("status_at_acceptance", sa.String(length=32), nullable=True),
        sa.Column("restored_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_booking_shipments")),
        sa.UniqueConstraint("booking_id", "shipment_id", name="uq_booking_shipment"),
    )
    op.create_index(op.f("ix_booking_shipments_booking_id"), "booking_shipments", ["booking_id"])
    op.create_index(op.f("ix_booking_shipments_shipment_id"), "booking_shipments", ["shipment_id"])

    op.create_table(
        "vehicle_assignments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("booking_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("vehicle_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("driver_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("assigned_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["driver_id"], ["driver_profiles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicle_assignments")),
    )
    op.create_index(op.f("ix_vehicle_assignments_booking_id"), "vehicle_assignments", ["booking_id"])
    op.create_index(op.f("ix_vehicle_assignments_driver_id"), "vehicle_assignments", ["driver_id"])
    op.create_index(op.f("ix_vehicle_assignments_status"), "vehicle_assignments", ["status"])
    op.create_index(op.f("ix_vehicle_assignments_vehicle_id"), "vehicle_assignments", ["vehicle_id"])
    op.create_index(
        "uq_active_vehicle_assignment",
        "vehicle_assignments",
        ["vehicle_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
        sqlite_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "uq_active_driver_assignment",
        "vehicle_assignments",
        ["driver_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active' AND driver_id IS NOT NULL"),
        sqlite_where=sa.text("status = 'active' AND driver_id IS NOT NULL"),
    )

    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("notification_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_index(op.f("ix_notifications_is_read"), "notifications", ["is_read"])
    op.create_index(op.f("ix_notifications_notification_type"), "notifications", ["notification_type"])
    op.create_index(op.f("ix_notifications_user_id"), "notifications", ["user_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_notifications_user_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_notification_type"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_is_read"), table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("uq_active_driver_assignment", table_name="vehicle_assignments")
    op.drop_index("uq_active_vehicle_assignment", table_name="vehicle_assignments")
    op.drop_index(op.f("ix_vehicle_assignments_vehicle_id"), table_name="vehicle_assignments")
    op.drop_index(op.f("ix_vehicle_assignments_status"), table_name="vehicle_assignments")
    op.drop_index(op.f("ix_vehicle_assignments_driver_id"), table_name="vehicle_assignments")
    op.drop_index(op.f("ix_vehicle_assignments_booking_id"), table_name="vehicle_assignments")
    op.drop_table("vehicle_assignments")
    op.drop_index(op.f("ix_booking_shipments_shipment_id"), table_name="booking_shipments")
    op.drop_index(op.f("ix_booking_shipments_booking_id"), table_name="booking_shipments")
    op.drop_table("booking_shipments")
    op.drop_index("uq_active_booking_per_proposal", table_name="bookings")
    op.drop_index(op.f("ix_bookings_transporter_id"), table_name="bookings")
    op.drop_index(op.f("ix_bookings_status"), table_name="bookings")
    op.drop_index(op.f("ix_bookings_route_plan_id"), table_name="bookings")
    op.drop_index(op.f("ix_bookings_proposal_id"), table_name="bookings")
    op.drop_index(op.f("ix_bookings_booking_code"), table_name="bookings")
    op.drop_table("bookings")
