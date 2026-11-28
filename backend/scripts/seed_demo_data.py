"""Idempotently seed interconnected demo operational data for all 4 roles."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.booking import Notification
from app.models.logistics import Shipment, ShipmentStatus, Vehicle
from app.models.pooling import ApprovalDecision
from app.models.profile import DriverProfile, TransporterProfile
from app.models.user import User
from app.schemas.booking import AssignBookingResourcesRequest, CreateBookingRequest
from app.schemas.logistics import ShipmentCargoInput, ShipmentCreate, VehicleCreate
from app.schemas.pooling import ApprovalDecisionRequest, PoolingProposalCreate
from app.schemas.routing import OptimizeRouteRequest
from app.schemas.trip import CreateTripRequest
from app.services.booking_service import (
    accept_booking,
    assign_booking_resources,
    create_booking,
)
from app.services.pooling_service import create_pooling_proposal, decide_proposal
from app.services.route_optimization_service import optimize_proposal_route
from app.services.shipment_service import create_shipment
from app.services.trip_service import create_trip, start_trip
from app.services.vehicle_service import register_vehicle
from scripts.seed_demo_accounts import seed_demo_accounts


def seed_demo_data() -> None:
    seed_demo_accounts()
    db = SessionLocal()
    try:
        biz_user = db.scalar(select(User).where(User.email == "ramesh@gunturspices.in"))
        trn_user = db.scalar(select(User).where(User.email == "srinivas@krishnafleet.in"))
        drv_user = db.scalar(
            select(User).where(User.email == "venkatesh@driver.ruralfreight.in")
        )
        adm_user = db.scalar(select(User).where(User.email == "admin@ruralfreight.in"))
        assert biz_user and trn_user and drv_user and adm_user

        trn_profile = db.scalar(
            select(TransporterProfile).where(TransporterProfile.user_id == trn_user.id)
        )
        drv_profile = db.scalar(
            select(DriverProfile).where(DriverProfile.user_id == drv_user.id)
        )
        assert trn_profile and drv_profile

        if drv_profile.transporter_id != trn_profile.id:
            drv_profile.transporter_id = trn_profile.id
            db.commit()
            print("Linked driver Venkatesh Babu to Krishna Valley Fleet Operators")

        existing_veh = db.scalar(
            select(Vehicle).where(Vehicle.registration_number == "AP07TX4821")
        )
        if existing_veh is not None:
            print("Demo operational data already seeded (AP07TX4821 exists).")
            return

        # 1. Vehicles for Transporter
        v1 = register_vehicle(
            db,
            trn_profile,
            VehicleCreate(
                registration_number="AP07TX4821",
                model_name="Tata Ace Gold",
                vehicle_type="mini_truck_1t",
                max_weight_kg=1000,
                max_volume_m3=5.2,
                deck_length_ft=7.2,
                deck_width_ft=4.9,
                is_covered=True,
                base_town="Guntur",
                latitude=16.3067,
                longitude=80.4365,
            ),
        )
        v2 = register_vehicle(
            db,
            trn_profile,
            VehicleCreate(
                registration_number="AP16BY9034",
                model_name="Ashok Leyland Dost+",
                vehicle_type="pickup_1_5t",
                max_weight_kg=1500,
                max_volume_m3=7.8,
                deck_length_ft=8.5,
                deck_width_ft=5.3,
                is_covered=True,
                base_town="Vijayawada",
                latitude=16.5062,
                longitude=80.648,
            ),
        )
        register_vehicle(
            db,
            trn_profile,
            VehicleCreate(
                registration_number="AP07CM2219",
                model_name="Mahindra Bolero Pik-Up",
                vehicle_type="closed_van_2t",
                max_weight_kg=2000,
                max_volume_m3=10.5,
                deck_length_ft=9.5,
                deck_width_ft=5.6,
                is_covered=True,
                base_town="Tenali",
                latitude=16.2428,
                longitude=80.64,
            ),
        )
        print("Created 3 vehicles for transporter")

        now = datetime.now(UTC)
        p_start = now + timedelta(hours=2)
        p_end = now + timedelta(hours=5)
        d_deadline = now + timedelta(hours=14)

        # 2. Shipments for Business
        s1 = create_shipment(
            db,
            biz_user,
            ShipmentCreate(
                title="Dry Red Chillies (20 Bags)",
                pickup_label="Guntur Mirchi Yard",
                pickup_address="Mirchi Yard Road, Guntur",
                pickup_town="Guntur",
                pickup_lat=16.3067,
                pickup_lng=80.4365,
                drop_label="Vijayawada Autonagar Hub",
                drop_address="Autonagar Gate 2, Vijayawada",
                drop_town="Vijayawada",
                drop_lat=16.5062,
                drop_lng=80.648,
                pickup_window_start=p_start,
                pickup_window_end=p_end,
                delivery_deadline=d_deadline,
                priority="normal",
                submit_immediately=True,
                cargo=ShipmentCargoInput(
                    description="Guntur Sannam S4 Dry Red Chillies",
                    category="agri_produce",
                    weight_kg=420,
                    length_cm=120,
                    width_cm=80,
                    height_cm=80,
                    package_count=20,
                    package_unit="bags",
                    is_stackable=True,
                    requires_covered_body=True,
                ),
            ),
        )
        s2 = create_shipment(
            db,
            biz_user,
            ShipmentCreate(
                title="Tenali Parboiled Rice (15 Bags)",
                pickup_label="Tenali Rice & Grain Mandi",
                pickup_address="Morrispet Mandi Road, Tenali",
                pickup_town="Tenali",
                pickup_lat=16.2428,
                pickup_lng=80.64,
                drop_label="Vijayawada Autonagar Hub",
                drop_address="Autonagar Gate 2, Vijayawada",
                drop_town="Vijayawada",
                drop_lat=16.5062,
                drop_lng=80.648,
                pickup_window_start=p_start,
                pickup_window_end=p_end,
                delivery_deadline=d_deadline,
                priority="normal",
                submit_immediately=True,
                cargo=ShipmentCargoInput(
                    description="Tenali Sona Masoori Rice Bags",
                    category="agri_produce",
                    weight_kg=360,
                    length_cm=110,
                    width_cm=80,
                    height_cm=70,
                    package_count=15,
                    package_unit="bags",
                    is_stackable=True,
                    requires_covered_body=True,
                ),
            ),
        )
        s3 = create_shipment(
            db,
            biz_user,
            ShipmentCreate(
                title="Turmeric Fingers (18 Bags)",
                pickup_label="Guntur Mirchi Yard",
                pickup_address="Yard Block C, Guntur",
                pickup_town="Guntur",
                pickup_lat=16.308,
                pickup_lng=80.439,
                drop_label="Vijayawada Kanuru Depot",
                drop_address="Kanuru Industrial Estate, Vijayawada",
                drop_town="Vijayawada",
                drop_lat=16.498,
                drop_lng=80.685,
                pickup_window_start=p_start + timedelta(days=1),
                pickup_window_end=p_end + timedelta(days=1),
                delivery_deadline=d_deadline + timedelta(days=1),
                priority="normal",
                submit_immediately=True,
                cargo=ShipmentCargoInput(
                    description="Duggirala Polished Turmeric Fingers",
                    category="agri_produce",
                    weight_kg=380,
                    length_cm=100,
                    width_cm=80,
                    height_cm=80,
                    package_count=18,
                    package_unit="bags",
                    is_stackable=True,
                    requires_covered_body=True,
                ),
            ),
        )
        s4 = create_shipment(
            db,
            biz_user,
            ShipmentCreate(
                title="Mangalagiri Cotton Bales (10 Bales)",
                pickup_label="Mangalagiri Handloom Co-op",
                pickup_address="Main Bazaar Road, Mangalagiri",
                pickup_town="Mangalagiri",
                pickup_lat=16.4307,
                pickup_lng=80.5525,
                drop_label="Vijayawada Kanuru Depot",
                drop_address="Kanuru Industrial Estate, Vijayawada",
                drop_town="Vijayawada",
                drop_lat=16.498,
                drop_lng=80.685,
                pickup_window_start=p_start + timedelta(days=1),
                pickup_window_end=p_end + timedelta(days=1),
                delivery_deadline=d_deadline + timedelta(days=1),
                priority="normal",
                submit_immediately=True,
                cargo=ShipmentCargoInput(
                    description="Handloom Grey Cotton Yarn Bales",
                    category="textile_bales",
                    weight_kg=410,
                    length_cm=115,
                    width_cm=85,
                    height_cm=75,
                    package_count=10,
                    package_unit="bales",
                    is_stackable=True,
                    requires_covered_body=True,
                ),
            ),
        )
        s5_delivered = create_shipment(
            db,
            biz_user,
            ShipmentCreate(
                title="Drip Irrigation Pipes (Delivered)",
                pickup_label="Guntur Agri Inputs Hub",
                pickup_address="Bypass Road, Guntur",
                pickup_town="Guntur",
                pickup_lat=16.31,
                pickup_lng=80.43,
                drop_label="Narasaraopet Agro Store",
                drop_address="Station Road, Narasaraopet",
                drop_town="Narasaraopet",
                drop_lat=16.2349,
                drop_lng=80.049,
                pickup_window_start=now - timedelta(days=2),
                pickup_window_end=now - timedelta(days=2) + timedelta(hours=3),
                delivery_deadline=now - timedelta(days=1),
                priority="low",
                submit_immediately=True,
                cargo=ShipmentCargoInput(
                    description="HDPE Drip Irrigation Coils",
                    category="farm_inputs",
                    weight_kg=540,
                    length_cm=150,
                    width_cm=90,
                    height_cm=80,
                    package_count=12,
                    package_unit="crates",
                    is_stackable=True,
                    requires_covered_body=False,
                ),
            ),
        )
        s5_row = db.get(Shipment, s5_delivered.id)
        if s5_row is not None:
            s5_row.status = ShipmentStatus.DELIVERED.value
            db.commit()
        print("Created 5 shipments for business")

        # 3. Proposal 1 -> Approved -> Route Optimized -> Booked -> Accepted -> Assigned -> Trip Started
        pool1 = create_pooling_proposal(
            db,
            biz_user,
            PoolingProposalCreate(
                corridor_name="Tenali–Guntur–Vijayawada",
                shipment_ids=[s1.id, s2.id],
                vehicle_id=v1.id,
                expires_in_hours=48,
            ),
        )
        decide_proposal(
            db,
            proposal_id=pool1.id,
            decision=ApprovalDecision.APPROVED,
            payload=ApprovalDecisionRequest(expected_version=1, remarks="Approved for dispatch"),
            current_user=biz_user,
            idempotency_key="seed-approve-pool1",
        )
        route1 = optimize_proposal_route(
            db,
            biz_user,
            OptimizeRouteRequest(proposal_id=pool1.id),
            idempotency_key="seed-opt-pool1",
        )
        booking1 = create_booking(
            db,
            biz_user,
            CreateBookingRequest(
                proposal_id=pool1.id,
                route_plan_id=route1.id,
                transporter_id=trn_profile.id,
            ),
            idempotency_key="seed-bkg-pool1",
        )
        accept_booking(db, trn_user, booking1.id, idempotency_key="seed-accept-bkg1")
        assign_booking_resources(
            db,
            trn_user,
            booking1.id,
            AssignBookingResourcesRequest(
                vehicle_id=v1.id,
                driver_id=drv_profile.id,
                notes="Morning Tenali-Guntur-Vijayawada corridor dispatch",
            ),
            idempotency_key="seed-assign-bkg1",
        )
        trip1 = create_trip(
            db,
            trn_user,
            CreateTripRequest(booking_id=booking1.id),
            idempotency_key="seed-trip-bkg1",
        )
        start_trip(db, drv_user, trip1.id)
        print(f"Created active Trip {trip1.trip_code} linking Business, Transporter, Vehicle, and Driver")

        # 4. Proposal 2 -> Proposed (pending business approval in PoolingProposalsPage)
        pool2 = create_pooling_proposal(
            db,
            biz_user,
            PoolingProposalCreate(
                corridor_name="Guntur–Mangalagiri–Vijayawada",
                shipment_ids=[s3.id, s4.id],
                vehicle_id=v2.id,
                expires_in_hours=48,
            ),
        )
        print(f"Created pending Pooling Proposal {pool2.code}")

        # 5. Admin notification for Lokesh Ravada
        db.add(
            Notification(
                user_id=adm_user.id,
                notification_type="system_seeded",
                title="Corridor Dispatch Active",
                message=f"Trip {trip1.trip_code} dispatched with {v1.registration_number} on Tenali–Guntur–Vijayawada.",
                entity_type="trip",
                entity_id=str(trip1.id),
                is_read=False,
            )
        )
        db.commit()
        print("Seeded relational demo data successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
