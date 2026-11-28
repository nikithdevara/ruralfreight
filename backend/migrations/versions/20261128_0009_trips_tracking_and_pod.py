"""Create Phase 7 trip, tracking, POD, exception, and custody recovery tables

Revision ID: 20261128_0009
Revises: 20261128_0008
Create Date: 2026-11-28 04:27:00
"""

from collections import defaultdict

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261128_0009"
down_revision = "20261128_0008"
branch_labels = None
depends_on = None


def _run_active_shipment_preflight_check() -> None:
    """Abort migration if any shipment has multiple active booking_shipments."""
    if op.get_context().as_sql:
        return
    conn = op.get_bind()
    conflict_shipments = conn.execute(
        sa.text(
            "SELECT shipment_id FROM booking_shipments "
            "WHERE is_active = :active_val "
            "GROUP BY shipment_id HAVING COUNT(*) > 1"
        ),
        {"active_val": True},
    ).fetchall()
    if not conflict_shipments:
        return

    shipment_ids = [row[0] for row in conflict_shipments]
    rows = conn.execute(
        sa.text(
            "SELECT bs.shipment_id, bs.booking_id, b.status "
            "FROM booking_shipments bs "
            "JOIN bookings b ON b.id = bs.booking_id "
            "WHERE bs.is_active = :active_val "
            "ORDER BY bs.shipment_id, bs.booking_id"
        ),
        {"active_val": True},
    ).fetchall()
    by_shipment: dict[str, list[str]] = defaultdict(list)
    conflict_set = {str(sid) for sid in shipment_ids}
    for sid, bid, bstatus in rows:
        if str(sid) in conflict_set:
            by_shipment[str(sid)].append(f"{bid} (status={bstatus})")

    summary = "; ".join(
        f"shipment_id={sid}: bookings=[{', '.join(bids)}]"
        for sid, bids in sorted(by_shipment.items())
    )
    raise RuntimeError(
        "Migration 20261128_0009 aborted: conflicting active booking_shipments detected "
        f"before creating uq_active_booking_per_shipment. Resolve manually: {summary}"
    )


def _run_downgrade_recovery_booking_check() -> None:
    """Refuse downgrade if any recovery bookings exist (would lose non-null proposal/route refs)."""
    if op.get_context().as_sql:
        return
    conn = op.get_bind()
    rows = conn.execute(
        sa.text(
            "SELECT id, booking_code, booking_type FROM bookings "
            "WHERE booking_type = 'recovery' OR proposal_id IS NULL OR route_plan_id IS NULL "
            "ORDER BY created_at"
        )
    ).fetchall()
    if rows:
        details = ", ".join(f"{r[1]} (id={r[0]}, type={r[2]})" for r in rows)
        raise RuntimeError(
            "Migration 20261128_0009 downgrade aborted: recovery booking(s) exist and cannot "
            f"be safely downgraded without data loss: {details}"
        )


def upgrade() -> None:
    op.create_table(
        "trips",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_code", sa.String(length=40), nullable=False),
        sa.Column("booking_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("route_plan_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("vehicle_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("driver_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transporter_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("pre_interruption_status", sa.String(length=32), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("interrupted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recovered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("current_lat", sa.Float(), nullable=True),
        sa.Column("current_lng", sa.Float(), nullable=True),
        sa.Column("last_location_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_tracking_source", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["driver_id"], ["driver_profiles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["route_plan_id"], ["route_plans.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["transporter_id"], ["transporter_profiles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trips")),
    )
    op.create_index(op.f("ix_trips_booking_id"), "trips", ["booking_id"])
    op.create_index(op.f("ix_trips_driver_id"), "trips", ["driver_id"])
    op.create_index(op.f("ix_trips_status"), "trips", ["status"])
    op.create_index(op.f("ix_trips_transporter_id"), "trips", ["transporter_id"])
    op.create_index(op.f("ix_trips_trip_code"), "trips", ["trip_code"], unique=True)
    op.create_index(op.f("ix_trips_vehicle_id"), "trips", ["vehicle_id"])
    op.create_index(
        "uq_active_trip_per_booking",
        "trips",
        ["booking_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('scheduled', 'en_route_to_pickup', 'in_transit', 'interrupted')"),
        sqlite_where=sa.text("status IN ('scheduled', 'en_route_to_pickup', 'in_transit', 'interrupted')"),
    )

    op.create_table(
        "trip_stops",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("stop_sequence", sa.Integer(), nullable=False),
        sa.Column("location_name", sa.String(length=255), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lng", sa.Float(), nullable=False),
        sa.Column("planned_arrival_min", sa.Integer(), nullable=False),
        sa.Column("planned_departure_min", sa.Integer(), nullable=False),
        sa.Column("service_duration_min", sa.Integer(), nullable=False),
        sa.Column("time_window_start_min", sa.Integer(), nullable=True),
        sa.Column("time_window_end_min", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("arrived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trip_stops")),
        sa.UniqueConstraint("trip_id", "stop_sequence", name="uq_trip_stop_sequence"),
    )
    op.create_index(op.f("ix_trip_stops_status"), "trip_stops", ["status"])
    op.create_index(op.f("ix_trip_stops_trip_id"), "trip_stops", ["trip_id"])

    op.create_table(
        "trip_stop_shipments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_stop_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("route_stop_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("action_type", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["route_stop_id"], ["route_stops.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_stop_id"], ["trip_stops.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trip_stop_shipments")),
        sa.UniqueConstraint("trip_id", "route_stop_id", name="uq_trip_route_stop"),
        sa.UniqueConstraint("trip_id", "shipment_id", "action_type", name="uq_trip_shipment_action"),
    )
    op.create_index(op.f("ix_trip_stop_shipments_shipment_id"), "trip_stop_shipments", ["shipment_id"])
    op.create_index(op.f("ix_trip_stop_shipments_status"), "trip_stop_shipments", ["status"])
    op.create_index(op.f("ix_trip_stop_shipments_trip_id"), "trip_stop_shipments", ["trip_id"])
    op.create_index(op.f("ix_trip_stop_shipments_trip_stop_id"), "trip_stop_shipments", ["trip_stop_id"])

    op.create_table(
        "delivery_proofs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_stop_shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("is_latest", sa.Boolean(), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recipient_name", sa.String(length=150), nullable=False),
        sa.Column("recipient_phone", sa.String(length=32), nullable=True),
        sa.Column("otp_or_signature_ref", sa.String(length=64), nullable=True),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("submitted_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("revoked_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revocation_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["revoked_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["submitted_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_stop_shipment_id"], ["trip_stop_shipments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["verified_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_delivery_proofs")),
        sa.UniqueConstraint("trip_stop_shipment_id", "revision_number", name="uq_pod_shipment_revision"),
    )
    op.create_index(op.f("ix_delivery_proofs_is_latest"), "delivery_proofs", ["is_latest"])
    op.create_index(op.f("ix_delivery_proofs_shipment_id"), "delivery_proofs", ["shipment_id"])
    op.create_index(op.f("ix_delivery_proofs_trip_id"), "delivery_proofs", ["trip_id"])
    op.create_index(op.f("ix_delivery_proofs_trip_stop_shipment_id"), "delivery_proofs", ["trip_stop_shipment_id"])
    op.create_index(op.f("ix_delivery_proofs_verification_status"), "delivery_proofs", ["verification_status"])
    op.create_index(
        "uq_latest_pod_per_shipment_stop",
        "delivery_proofs",
        ["trip_stop_shipment_id"],
        unique=True,
        postgresql_where=sa.text("is_latest = true"),
        sqlite_where=sa.text("is_latest = 1"),
    )

    op.create_table(
        "tracking_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_stop_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.String(length=48), nullable=False),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lng", sa.Float(), nullable=True),
        sa.Column("accuracy_m", sa.Float(), nullable=True),
        sa.Column("speed_kmh", sa.Float(), nullable=True),
        sa.Column("heading_deg", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("is_live_gps", sa.Boolean(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["recorded_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_stop_id"], ["trip_stops.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tracking_events")),
        sa.UniqueConstraint("trip_id", "event_type", "recorded_at", "source", name="uq_tracking_event_dedup"),
    )
    op.create_index("ix_tracking_events_trip_recorded", "tracking_events", ["trip_id", "recorded_at"])
    op.create_index(op.f("ix_tracking_events_trip_id"), "tracking_events", ["trip_id"])
    op.create_index(
        "ix_tracking_events_trip_source_received",
        "tracking_events",
        ["trip_id", "source", "received_at"],
    )

    op.create_table(
        "trip_exceptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_stop_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("trip_stop_shipment_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reason_code", sa.String(length=48), nullable=False),
        sa.Column("severity", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("supporting_document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reported_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_action", sa.String(length=48), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["reported_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["resolved_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["supporting_document_id"], ["documents.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_stop_id"], ["trip_stops.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_stop_shipment_id"], ["trip_stop_shipments.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trip_exceptions")),
    )
    op.create_index(op.f("ix_trip_exceptions_shipment_id"), "trip_exceptions", ["shipment_id"])
    op.create_index(op.f("ix_trip_exceptions_status"), "trip_exceptions", ["status"])
    op.create_index(op.f("ix_trip_exceptions_trip_id"), "trip_exceptions", ["trip_id"])

    op.create_table(
        "shipment_custody_recoveries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("exception_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recovery_action", sa.String(length=48), nullable=False),
        sa.Column("recovery_status", sa.String(length=32), nullable=False),
        sa.Column("previous_shipment_status", sa.String(length=32), nullable=False),
        sa.Column("resulting_shipment_status", sa.String(length=32), nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("receiving_transporter_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("receiving_party_name", sa.String(length=150), nullable=True),
        sa.Column("handover_accepted_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("handover_accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("handover_rejection_reason", sa.Text(), nullable=True),
        sa.Column("claimed_by_booking_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("evidence_document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("reconciled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["claimed_by_booking_id"], ["bookings.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["evidence_document_id"], ["documents.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["exception_id"], ["trip_exceptions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["handover_accepted_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["receiving_transporter_id"], ["transporter_profiles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["shipment_id"], ["shipments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shipment_custody_recoveries")),
        sa.UniqueConstraint("trip_id", "shipment_id", "attempt_number", name="uq_trip_shipment_recovery_attempt"),
    )
    op.create_index(op.f("ix_shipment_custody_recoveries_recovery_status"), "shipment_custody_recoveries", ["recovery_status"])
    op.create_index(op.f("ix_shipment_custody_recoveries_shipment_id"), "shipment_custody_recoveries", ["shipment_id"])
    op.create_index(op.f("ix_shipment_custody_recoveries_trip_id"), "shipment_custody_recoveries", ["trip_id"])
    op.create_index(
        "uq_pending_recovery_per_trip_shipment",
        "shipment_custody_recoveries",
        ["trip_id", "shipment_id"],
        unique=True,
        postgresql_where=sa.text("recovery_status = 'pending_acceptance'"),
        sqlite_where=sa.text("recovery_status = 'pending_acceptance'"),
    )
    op.create_index(
        "uq_finalized_recovery_per_trip_shipment",
        "shipment_custody_recoveries",
        ["trip_id", "shipment_id"],
        unique=True,
        postgresql_where=sa.text("recovery_status IN ('accepted', 'finalized')"),
        sqlite_where=sa.text("recovery_status IN ('accepted', 'finalized')"),
    )
    op.create_index(
        "uq_unclaimed_transfer_per_shipment",
        "shipment_custody_recoveries",
        ["shipment_id"],
        unique=True,
        postgresql_where=sa.text(
            "recovery_action = 'transferred_to_transporter' "
            "AND recovery_status IN ('pending_acceptance', 'accepted') "
            "AND claimed_by_booking_id IS NULL"
        ),
        sqlite_where=sa.text(
            "recovery_action = 'transferred_to_transporter' "
            "AND recovery_status IN ('pending_acceptance', 'accepted') "
            "AND claimed_by_booking_id IS NULL"
        ),
    )

    # Extend bookings for recovery bookings + mutually exclusive constraints
    op.add_column(
        "bookings",
        sa.Column("booking_type", sa.String(length=24), server_default="pooled", nullable=False),
    )
    op.add_column(
        "bookings",
        sa.Column("source_recovery_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index(op.f("ix_bookings_source_recovery_id"), "bookings", ["source_recovery_id"])
    op.create_foreign_key(
        "fk_bookings_source_recovery_id_shipment_custody_recoveries",
        "bookings",
        "shipment_custody_recoveries",
        ["source_recovery_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.alter_column("bookings", "proposal_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.alter_column("bookings", "route_plan_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.create_check_constraint(
        "ck_booking_type_valid",
        "bookings",
        "booking_type IN ('pooled', 'recovery')",
    )
    op.create_check_constraint(
        "ck_booking_type_refs",
        "bookings",
        "(booking_type = 'pooled' AND proposal_id IS NOT NULL AND route_plan_id IS NOT NULL "
        "AND source_recovery_id IS NULL) OR "
        "(booking_type = 'recovery' AND proposal_id IS NULL AND route_plan_id IS NULL "
        "AND source_recovery_id IS NOT NULL)",
    )
    op.drop_index("uq_active_booking_per_proposal", table_name="bookings")
    op.create_index(
        "uq_active_booking_per_proposal",
        "bookings",
        ["proposal_id"],
        unique=True,
        postgresql_where=sa.text(
            "proposal_id IS NOT NULL AND status IN "
            "('pending_acceptance', 'accepted', 'assigned', 'in_progress', 'interrupted')"
        ),
        sqlite_where=sa.text(
            "proposal_id IS NOT NULL AND status IN "
            "('pending_acceptance', 'accepted', 'assigned', 'in_progress', 'interrupted')"
        ),
    )
    op.create_index(
        "uq_recovery_booking_per_source",
        "bookings",
        ["source_recovery_id"],
        unique=True,
        postgresql_where=sa.text("source_recovery_id IS NOT NULL"),
        sqlite_where=sa.text("source_recovery_id IS NOT NULL"),
    )

    # Extend booking_shipments with is_active + preflight safeguard
    op.add_column(
        "booking_shipments",
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
    )
    op.create_index(op.f("ix_booking_shipments_is_active"), "booking_shipments", ["is_active"])
    op.execute(
        sa.text(
            "UPDATE booking_shipments SET is_active = :inactive "
            "WHERE booking_id IN ("
            "SELECT id FROM bookings WHERE status IN ('rejected', 'cancelled', 'completed')"
            ")"
        ).bindparams(inactive=False)
    )
    _run_active_shipment_preflight_check()
    op.create_index(
        "uq_active_booking_per_shipment",
        "booking_shipments",
        ["shipment_id"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
        sqlite_where=sa.text("is_active = 1"),
    )


def downgrade() -> None:
    _run_downgrade_recovery_booking_check()

    op.drop_index("uq_active_booking_per_shipment", table_name="booking_shipments")
    op.drop_index(op.f("ix_booking_shipments_is_active"), table_name="booking_shipments")
    op.drop_column("booking_shipments", "is_active")

    op.drop_index("uq_recovery_booking_per_source", table_name="bookings")
    op.drop_index("uq_active_booking_per_proposal", table_name="bookings")
    op.create_index(
        "uq_active_booking_per_proposal",
        "bookings",
        ["proposal_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending_acceptance', 'accepted', 'assigned', 'in_progress')"),
        sqlite_where=sa.text("status IN ('pending_acceptance', 'accepted', 'assigned', 'in_progress')"),
    )
    op.drop_constraint("ck_booking_type_refs", "bookings", type_="check")
    op.drop_constraint("ck_booking_type_valid", "bookings", type_="check")
    op.alter_column("bookings", "route_plan_id", existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.alter_column("bookings", "proposal_id", existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.drop_constraint(
        "fk_bookings_source_recovery_id_shipment_custody_recoveries",
        "bookings",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_bookings_source_recovery_id"), table_name="bookings")
    op.drop_column("bookings", "source_recovery_id")
    op.drop_column("bookings", "booking_type")

    op.drop_index("uq_unclaimed_transfer_per_shipment", table_name="shipment_custody_recoveries")
    op.drop_index("uq_finalized_recovery_per_trip_shipment", table_name="shipment_custody_recoveries")
    op.drop_index("uq_pending_recovery_per_trip_shipment", table_name="shipment_custody_recoveries")
    op.drop_index(op.f("ix_shipment_custody_recoveries_trip_id"), table_name="shipment_custody_recoveries")
    op.drop_index(op.f("ix_shipment_custody_recoveries_shipment_id"), table_name="shipment_custody_recoveries")
    op.drop_index(op.f("ix_shipment_custody_recoveries_recovery_status"), table_name="shipment_custody_recoveries")
    op.drop_table("shipment_custody_recoveries")

    op.drop_index(op.f("ix_trip_exceptions_trip_id"), table_name="trip_exceptions")
    op.drop_index(op.f("ix_trip_exceptions_status"), table_name="trip_exceptions")
    op.drop_index(op.f("ix_trip_exceptions_shipment_id"), table_name="trip_exceptions")
    op.drop_table("trip_exceptions")

    op.drop_index("ix_tracking_events_trip_source_received", table_name="tracking_events")
    op.drop_index(op.f("ix_tracking_events_trip_id"), table_name="tracking_events")
    op.drop_index("ix_tracking_events_trip_recorded", table_name="tracking_events")
    op.drop_table("tracking_events")

    op.drop_index("uq_latest_pod_per_shipment_stop", table_name="delivery_proofs")
    op.drop_index(op.f("ix_delivery_proofs_verification_status"), table_name="delivery_proofs")
    op.drop_index(op.f("ix_delivery_proofs_trip_stop_shipment_id"), table_name="delivery_proofs")
    op.drop_index(op.f("ix_delivery_proofs_trip_id"), table_name="delivery_proofs")
    op.drop_index(op.f("ix_delivery_proofs_shipment_id"), table_name="delivery_proofs")
    op.drop_index(op.f("ix_delivery_proofs_is_latest"), table_name="delivery_proofs")
    op.drop_table("delivery_proofs")

    op.drop_index(op.f("ix_trip_stop_shipments_trip_stop_id"), table_name="trip_stop_shipments")
    op.drop_index(op.f("ix_trip_stop_shipments_trip_id"), table_name="trip_stop_shipments")
    op.drop_index(op.f("ix_trip_stop_shipments_status"), table_name="trip_stop_shipments")
    op.drop_index(op.f("ix_trip_stop_shipments_shipment_id"), table_name="trip_stop_shipments")
    op.drop_table("trip_stop_shipments")

    op.drop_index(op.f("ix_trip_stops_trip_id"), table_name="trip_stops")
    op.drop_index(op.f("ix_trip_stops_status"), table_name="trip_stops")
    op.drop_table("trip_stops")

    op.drop_index("uq_active_trip_per_booking", table_name="trips")
    op.drop_index(op.f("ix_trips_vehicle_id"), table_name="trips")
    op.drop_index(op.f("ix_trips_trip_code"), table_name="trips")
    op.drop_index(op.f("ix_trips_transporter_id"), table_name="trips")
    op.drop_index(op.f("ix_trips_status"), table_name="trips")
    op.drop_index(op.f("ix_trips_driver_id"), table_name="trips")
    op.drop_index(op.f("ix_trips_booking_id"), table_name="trips")
    op.drop_table("trips")
