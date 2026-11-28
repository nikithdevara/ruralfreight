"""Create route plans, route stops, and cost allocations tables

Revision ID: 20261128_0005
Revises: 20261128_0004
Create Date: 2026-11-28 03:15:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261128_0005"
down_revision = "20261128_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "route_plans",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("proposal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("proposal_version", sa.Integer(), nullable=False),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("optimization_status", sa.String(length=32), nullable=False),
        sa.Column("routing_provider_name", sa.String(length=100), nullable=False),
        sa.Column("distance_source", sa.String(length=64), nullable=False),
        sa.Column("is_approximate", sa.Boolean(), nullable=False),
        sa.Column("is_valid", sa.Boolean(), nullable=False),
        sa.Column("invalidation_reason", sa.Text(), nullable=True),
        sa.Column("total_distance_km", sa.Float(), nullable=False),
        sa.Column("total_duration_min", sa.Integer(), nullable=False),
        sa.Column("estimated_total_cost_inr", sa.Float(), nullable=False),
        sa.Column("allocation_method", sa.String(length=32), nullable=False),
        sa.Column("is_manual_override", sa.Boolean(), nullable=False),
        sa.Column("solver_notes_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["proposal_id"], ["pooling_proposals.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_route_plans")),
    )
    op.create_index(op.f("ix_route_plans_is_valid"), "route_plans", ["is_valid"])
    op.create_index(op.f("ix_route_plans_proposal_id"), "route_plans", ["proposal_id"])

    op.create_table(
        "route_stops",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("route_plan_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("vehicle_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("stop_sequence", sa.Integer(), nullable=False),
        sa.Column("stop_type", sa.String(length=16), nullable=False),
        sa.Column("location_name", sa.String(length=255), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lng", sa.Float(), nullable=False),
        sa.Column("planned_arrival_min", sa.Integer(), nullable=False),
        sa.Column("planned_departure_min", sa.Integer(), nullable=False),
        sa.Column("service_duration_min", sa.Integer(), nullable=False),
        sa.Column("cumulative_load_kg", sa.Float(), nullable=False),
        sa.Column("cumulative_volume_m3", sa.Float(), nullable=False),
        sa.Column("time_window_start_min", sa.Integer(), nullable=True),
        sa.Column("time_window_end_min", sa.Integer(), nullable=True),
        sa.Column("is_constraint_valid", sa.Boolean(), nullable=False),
        sa.Column("validation_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["route_plan_id"], ["route_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_route_stops")),
        sa.UniqueConstraint("route_plan_id", "vehicle_id", "stop_sequence", name="uq_route_plan_vehicle_seq"),
    )
    op.create_index(op.f("ix_route_stops_route_plan_id"), "route_stops", ["route_plan_id"])
    op.create_index(op.f("ix_route_stops_shipment_id"), "route_stops", ["shipment_id"])
    op.create_index(op.f("ix_route_stops_vehicle_id"), "route_stops", ["vehicle_id"])

    op.create_table(
        "cost_allocations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("route_plan_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("allocation_method", sa.String(length=32), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("volume_m3", sa.Float(), nullable=False),
        sa.Column("distance_contribution_km", sa.Float(), nullable=False),
        sa.Column("share_ratio", sa.Float(), nullable=False),
        sa.Column("allocated_cost_inr", sa.Float(), nullable=False),
        sa.Column("is_estimate", sa.Boolean(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["route_plan_id"], ["route_plans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cost_allocations")),
        sa.UniqueConstraint("route_plan_id", "business_id", name="uq_route_plan_business_allocation"),
    )
    op.create_index(op.f("ix_cost_allocations_business_id"), "cost_allocations", ["business_id"])
    op.create_index(op.f("ix_cost_allocations_route_plan_id"), "cost_allocations", ["route_plan_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_cost_allocations_route_plan_id"), table_name="cost_allocations")
    op.drop_index(op.f("ix_cost_allocations_business_id"), table_name="cost_allocations")
    op.drop_table("cost_allocations")
    op.drop_index(op.f("ix_route_stops_vehicle_id"), table_name="route_stops")
    op.drop_index(op.f("ix_route_stops_shipment_id"), table_name="route_stops")
    op.drop_index(op.f("ix_route_stops_route_plan_id"), table_name="route_stops")
    op.drop_table("route_stops")
    op.drop_index(op.f("ix_route_plans_proposal_id"), table_name="route_plans")
    op.drop_index(op.f("ix_route_plans_is_valid"), table_name="route_plans")
    op.drop_table("route_plans")
