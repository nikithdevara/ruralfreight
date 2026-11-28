from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path / "uploads"))
    get_settings.cache_clear()

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    get_settings.cache_clear()


def _register(client: TestClient, *, role: str, email: str, phone: str, org: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "accountType": role,
            "fullName": f"{role.title()} User",
            "email": email,
            "phone": phone,
            "password": "StrongPassword123!",
            "organizationOrVehicle": org,
            "town": "Guntur",
            "district": "Guntur",
            "pincode": "522001",
        },
    )
    assert res.status_code == 201
    return str(res.json()["accessToken"])


def _shipment_payload(*, submit: bool = True, title: str = "Guntur Chilli Bags") -> dict:
    return {
        "title": title,
        "pickupLabel": "Guntur Mirchi Yard",
        "pickupAddress": "Plot 14, AMC Yard, Guntur",
        "pickupTown": "Guntur",
        "pickupLat": 16.3067,
        "pickupLng": 80.4365,
        "dropLabel": "Vijayawada Autonagar Hub",
        "dropAddress": "Block C, Jawahar Autonagar",
        "dropTown": "Vijayawada",
        "dropLat": 16.5062,
        "dropLng": 80.648,
        "pickupWindowStart": "2026-11-29T07:00:00Z",
        "pickupWindowEnd": "2026-11-29T10:00:00Z",
        "deliveryDeadline": "2026-11-29T16:00:00Z",
        "priority": "normal",
        "submitImmediately": submit,
        "cargo": {
            "description": "14 gunny bags of dried red chilli",
            "category": "agri_produce",
            "weightKg": 420,
            "lengthCm": 120,
            "widthCm": 100,
            "heightCm": 110,
            "packageCount": 14,
            "packageUnit": "bags",
            "isStackable": True,
            "requiresCoveredBody": True,
        },
    }


def test_vehicle_crud_duplicate_and_ownership(client: TestClient) -> None:
    trn_a = _register(
        client, role="transporter", email="ta@rf.in", phone="+919848090001", org="Fleet A"
    )
    trn_b = _register(
        client, role="transporter", email="tb@rf.in", phone="+919848090002", org="Fleet B"
    )
    biz = _register(
        client, role="business", email="bizv@rf.in", phone="+919848090003", org="Mill"
    )

    vehicle_body = {
        "registrationNumber": "ap-07-tx-4821",
        "modelName": "Tata Ace Gold",
        "vehicleType": "mini_truck_1t",
        "maxWeightKg": 1000,
        "maxVolumeM3": 4.5,
        "deckLengthFt": 7.2,
        "deckWidthFt": 4.9,
        "isCovered": True,
        "baseTown": "Guntur",
    }
    created = client.post(
        "/api/v1/vehicles",
        headers={"Authorization": f"Bearer {trn_a}"},
        json=vehicle_body,
    )
    assert created.status_code == 201
    veh_id = created.json()["id"]
    assert created.json()["registrationNumber"] == "AP-07-TX-4821"

    # Duplicate registration rejected
    dup = client.post(
        "/api/v1/vehicles",
        headers={"Authorization": f"Bearer {trn_b}"},
        json=vehicle_body,
    )
    assert dup.status_code == 409
    assert dup.json()["code"] == "DUPLICATE_VEHICLE_REGISTRATION"

    # Business cannot create or list vehicles
    assert (
        client.get(
            "/api/v1/vehicles", headers={"Authorization": f"Bearer {biz}"}
        ).status_code
        == 403
    )

    # Transporter B cannot read or update Transporter A's vehicle
    assert (
        client.get(
            f"/api/v1/vehicles/{veh_id}",
            headers={"Authorization": f"Bearer {trn_b}"},
        ).status_code
        == 403
    )

    # Valid status transition: available -> maintenance -> available
    st1 = client.patch(
        f"/api/v1/vehicles/{veh_id}/status",
        headers={"Authorization": f"Bearer {trn_a}"},
        json={"status": "maintenance"},
    )
    assert st1.status_code == 200
    assert st1.json()["status"] == "maintenance"

    # Invalid status transition: maintenance -> in_transit
    bad_st = client.patch(
        f"/api/v1/vehicles/{veh_id}/status",
        headers={"Authorization": f"Bearer {trn_a}"},
        json={"status": "in_transit"},
    )
    assert bad_st.status_code == 400
    assert bad_st.json()["code"] == "INVALID_VEHICLE_TRANSITION"

    # Deactivating vehicle forces offline and blocks marking available
    deact = client.patch(
        f"/api/v1/vehicles/{veh_id}",
        headers={"Authorization": f"Bearer {trn_a}"},
        json={"isActive": False},
    )
    assert deact.status_code == 200
    assert deact.json()["status"] == "offline"
    react_avail = client.patch(
        f"/api/v1/vehicles/{veh_id}/status",
        headers={"Authorization": f"Bearer {trn_a}"},
        json={"status": "available"},
    )
    assert react_avail.status_code == 400
    assert react_avail.json()["code"] == "VEHICLE_INACTIVE"


def test_shipment_crud_history_pagination_and_ownership(client: TestClient) -> None:
    biz_a = _register(
        client, role="business", email="sa@rf.in", phone="+919848091001", org="Mill A"
    )
    biz_b = _register(
        client, role="business", email="sb@rf.in", phone="+919848091002", org="Mill B"
    )
    trn = _register(
        client, role="transporter", email="st@rf.in", phone="+919848091003", org="Fleet"
    )

    # Invalid window rejected
    bad_payload = _shipment_payload()
    bad_payload["pickupWindowEnd"] = "2026-11-29T06:00:00Z"
    assert (
        client.post(
            "/api/v1/shipments",
            headers={"Authorization": f"Bearer {biz_a}"},
            json=bad_payload,
        ).status_code
        == 422
    )

    # Create draft shipment -> submit -> cancel -> verify immutable history
    created = client.post(
        "/api/v1/shipments",
        headers={"Authorization": f"Bearer {biz_a}"},
        json=_shipment_payload(submit=False),
    )
    assert created.status_code == 201
    shp_id = created.json()["id"]
    assert created.json()["status"] == "draft"
    assert created.json()["estimatedSoloCostInr"] > 0

    # Transporter blocked from business shipment creation
    assert (
        client.post(
            "/api/v1/shipments",
            headers={"Authorization": f"Bearer {trn}"},
            json=_shipment_payload(),
        ).status_code
        == 403
    )

    # Business B blocked from Business A's shipment
    assert (
        client.get(
            f"/api/v1/shipments/{shp_id}",
            headers={"Authorization": f"Bearer {biz_b}"},
        ).status_code
        == 403
    )

    # Update draft -> submitted
    sub = client.patch(
        f"/api/v1/shipments/{shp_id}",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"status": "submitted"},
    )
    assert sub.status_code == 200
    assert sub.json()["status"] == "submitted"

    # Cancel submitted
    cancelled = client.post(
        f"/api/v1/shipments/{shp_id}/cancel",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"remarks": "Rescheduled to next day"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    # Cancelled shipment cannot transition back
    reopen = client.patch(
        f"/api/v1/shipments/{shp_id}",
        headers={"Authorization": f"Bearer {biz_a}"},
        json={"status": "submitted"},
    )
    assert reopen.status_code == 400

    # Status history recorded all 3 transitions
    hist = client.get(
        f"/api/v1/shipments/{shp_id}/history",
        headers={"Authorization": f"Bearer {biz_a}"},
    )
    assert hist.status_code == 200
    statuses = [h["newStatus"] for h in hist.json()]
    assert statuses == ["draft", "submitted", "cancelled"]

    # Pagination & search
    listed = client.get(
        "/api/v1/shipments?search=Chilli&page=1&pageSize=10",
        headers={"Authorization": f"Bearer {biz_a}"},
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1


def test_secure_document_upload_validation_and_ownership(client: TestClient) -> None:
    biz_a = _register(
        client, role="business", email="da@rf.in", phone="+919848092001", org="Doc Mill A"
    )
    biz_b = _register(
        client, role="business", email="db@rf.in", phone="+919848092002", org="Doc Mill B"
    )

    # Disallowed file extension rejected
    bad_ext = client.post(
        "/api/v1/documents",
        headers={"Authorization": f"Bearer {biz_a}"},
        data={"category": "business_kyc"},
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Path traversal filename rejected
    traversal = client.post(
        "/api/v1/documents",
        headers={"Authorization": f"Bearer {biz_a}"},
        data={"category": "business_kyc"},
        files={"file": ("../../etc/passwd.pdf", b"%PDF-1.4", "application/pdf")},
    )
    assert traversal.status_code == 400

    # Oversized upload (>5 MB) rejected
    oversized = client.post(
        "/api/v1/documents",
        headers={"Authorization": f"Bearer {biz_a}"},
        data={"category": "business_kyc"},
        files={"file": ("big.pdf", b"x" * (5 * 1024 * 1024 + 10), "application/pdf")},
    )
    assert oversized.status_code == 413

    # Spoofed PDF (HTML/script disguised with .pdf extension & application/pdf MIME) rejected
    spoofed = client.post(
        "/api/v1/documents",
        headers={"Authorization": f"Bearer {biz_a}"},
        data={"category": "business_kyc"},
        files={"file": ("spoof.pdf", b"<script>alert(1)</script>", "application/pdf")},
    )
    assert spoofed.status_code == 400
    assert spoofed.json()["code"] == "INVALID_FILE_SIGNATURE"

    # Valid PDF upload succeeds
    ok = client.post(
        "/api/v1/documents",
        headers={"Authorization": f"Bearer {biz_a}"},
        data={"category": "business_kyc"},
        files={"file": ("gst_cert.pdf", b"%PDF-1.4 valid content", "application/pdf")},
    )
    assert ok.status_code == 201
    doc_id = ok.json()["id"]
    assert ok.json()["originalFilename"] == "gst_cert.pdf"

    # Owner can download
    dl = client.get(
        f"/api/v1/documents/{doc_id}/download",
        headers={"Authorization": f"Bearer {biz_a}"},
    )
    assert dl.status_code == 200
    assert dl.content == b"%PDF-1.4 valid content"

    # Unrelated Business B blocked
    forbidden_dl = client.get(
        f"/api/v1/documents/{doc_id}/download",
        headers={"Authorization": f"Bearer {biz_b}"},
    )
    assert forbidden_dl.status_code == 403
