"""Create logistics and documents tables

Revision ID: 20261128_0003
Revises: 20261128_0002
Create Date: 2026-11-28 02:50:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261128_0003"
down_revision = "20261128_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vehicles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transporter_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("registration_number", sa.String(length=32), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("vehicle_type", sa.String(length=48), nullable=False),
        sa.Column("max_weight_kg", sa.Float(), nullable=False),
        sa.Column("max_volume_m3", sa.Float(), nullable=False),
        sa.Column("available_weight_kg", sa.Float(), nullable=False),
        sa.Column("available_volume_m3", sa.Float(), nullable=False),
        sa.Column("deck_length_ft", sa.Float(), nullable=False),
        sa.Column("deck_width_ft", sa.Float(), nullable=False),
        sa.Column("is_covered", sa.Boolean(), nullable=False),
        sa.Column("base_town", sa.String(length=100), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["transporter_id"], ["transporter_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicles")),
    )
    op.create_index(op.f("ix_vehicles_base_town"), "vehicles", ["base_town"])
    op.create_index(op.f("ix_vehicles_registration_number"), "vehicles", ["registration_number"], unique=True)
    op.create_index(op.f("ix_vehicles_status"), "vehicles", ["status"])
    op.create_index(op.f("ix_vehicles_transporter_id"), "vehicles", ["transporter_id"])

    op.create_table(
        "shipments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reference_code", sa.String(length=40), nullable=False),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("pickup_label", sa.String(length=150), nullable=False),
        sa.Column("pickup_address", sa.String(length=255), nullable=False),
        sa.Column("pickup_town", sa.String(length=100), nullable=False),
        sa.Column("pickup_lat", sa.Float(), nullable=True),
        sa.Column("pickup_lng", sa.Float(), nullable=True),
        sa.Column("drop_label", sa.String(length=150), nullable=False),
        sa.Column("drop_address", sa.String(length=255), nullable=False),
        sa.Column("drop_town", sa.String(length=100), nullable=False),
        sa.Column("drop_lat", sa.Float(), nullable=True),
        sa.Column("drop_lng", sa.Float(), nullable=True),
        sa.Column("pickup_window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pickup_window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivery_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("priority", sa.String(length=24), nullable=False),
        sa.Column("estimated_solo_cost_inr", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shipments")),
    )
    op.create_index(op.f("ix_shipments_business_id"), "shipments", ["business_id"])
    op.create_index(op.f("ix_shipments_drop_town"), "shipments", ["drop_town"])
    op.create_index(op.f("ix_shipments_pickup_town"), "shipments", ["pickup_town"])
    op.create_index(op.f("ix_shipments_reference_code"), "shipments", ["reference_code"], unique=True)
    op.create_index(op.f("ix_shipments_status"), "shipments", ["status"])

    op.create_table(
        "shipment_cargos",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("description", sa.String(length=300), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("volume_m3", sa.Float(), nullable=False),
        sa.Column("length_cm", sa.Float(), nullable=False),
        sa.Column("width_cm", sa.Float(), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=False),
        sa.Column("package_count", sa.Integer(), nullable=False),
        sa.Column("package_unit", sa.String(length=24), nullable=False),
        sa.Column("is_stackable", sa.Boolean(), nullable=False),
        sa.Column("requires_covered_body", sa.Boolean(), nullable=False),
        sa.Column("handling_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shipment_cargos")),
        sa.UniqueConstraint("shipment_id", name=op.f("uq_shipment_cargos_shipment_id")),
    )

    op.create_table(
        "shipment_status_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("changed_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("remarks", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["changed_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shipment_status_history")),
    )
    op.create_index(op.f("ix_shipment_status_history_shipment_id"), "shipment_status_history", ["shipment_id"])

    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("business_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_documents")),
    )
    op.create_index(op.f("ix_documents_business_id"), "documents", ["business_id"])
    op.create_index(op.f("ix_documents_category"), "documents", ["category"])
    op.create_index(op.f("ix_documents_owner_user_id"), "documents", ["owner_user_id"])
    op.create_index(op.f("ix_documents_shipment_id"), "documents", ["shipment_id"])
    op.create_index(op.f("ix_documents_storage_key"), "documents", ["storage_key"], unique=True)


def downgrade() -> None:
    op.drop_table("documents")
    op.drop_table("shipment_status_history")
    op.drop_table("shipment_cargos")
    op.drop_table("shipments")
    op.drop_table("vehicles")
