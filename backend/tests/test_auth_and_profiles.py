from collections.abc import Generator
from datetime import timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, create_refresh_token
from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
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


def _register_account(
    client: TestClient,
    *,
    account_type: str = "business",
    email: str,
    phone: str,
    org: str,
) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "accountType": account_type,
            "fullName": "Test User",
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
    return res.json()


def test_register_disallows_admin_self_registration(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "accountType": "admin",
            "fullName": "Fake Admin",
            "email": "admin@evil.in",
            "phone": "+919999999999",
            "password": "StrongPassword123!",
            "organizationOrVehicle": "Ops",
            "town": "Guntur",
        },
    )
    assert res.status_code == 422


def test_duplicate_registration_rejected(client: TestClient) -> None:
    _register_account(client, email="dup@guntur.in", phone="+919848010001", org="Mill 1")
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "accountType": "business",
            "fullName": "Dup User",
            "email": "dup@guntur.in",
            "phone": "+919848010002",
            "password": "StrongPassword123!",
            "organizationOrVehicle": "Mill 2",
            "town": "Guntur",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["code"] == "ACCOUNT_EXISTS"


def test_register_login_and_me(client: TestClient) -> None:
    reg = _register_account(
        client, email="biz1@guntur.in", phone="+919848011111", org="Sri Lakshmi Rice Mill"
    )
    assert reg["user"]["role"] == "business"
    assert reg["accessToken"]

    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "biz1@guntur.in", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    assert "rf_refresh_token" in login_res.cookies
    set_cookie = login_res.headers.get("set-cookie", "").lower()
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "path=/api/v1/auth" in set_cookie

    token = login_res.json()["accessToken"]
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "biz1@guntur.in"


def test_expired_access_token_rejected(client: TestClient) -> None:
    reg = _register_account(
        client, email="exp@guntur.in", phone="+919848011112", org="Exp Mill"
    )
    expired_access = create_access_token(
        user_id=UUID(reg["user"]["id"]),
        role="business",
        expires_delta=timedelta(seconds=-5),
    )
    res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_access}"},
    )
    assert res.status_code == 401
    assert res.json()["code"] == "TOKEN_EXPIRED"


def test_invalid_and_expired_refresh_tokens_rejected(client: TestClient) -> None:
    reg = _register_account(
        client, email="rex@guntur.in", phone="+919848011113", org="Rex Mill"
    )
    bad = client.post("/api/v1/auth/refresh", json={"refreshToken": "not-a-jwt"})
    assert bad.status_code == 401
    assert bad.json()["code"] == "INVALID_REFRESH_TOKEN"

    expired_rt, _ = create_refresh_token(
        user_id=UUID(reg["user"]["id"]),
        family_id=UUID("00000000-0000-0000-0000-000000000001"),
        expires_delta=timedelta(seconds=-10),
    )
    exp_res = client.post("/api/v1/auth/refresh", json={"refreshToken": expired_rt})
    assert exp_res.status_code == 401


def test_invalid_login_returns_401(client: TestClient) -> None:
    _register_account(
        client, email="biz2@guntur.in", phone="+919848022222", org="Guntur Spices"
    )
    res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "biz2@guntur.in", "password": "WrongPassword!"},
    )
    assert res.status_code == 401


def test_refresh_rotation_reuse_revokes_only_compromised_family(
    client: TestClient,
) -> None:
    reg = _register_account(
        client, email="rot@guntur.in", phone="+919848033333", org="Tenali Traders"
    )
    # Second independent login creates an unrelated session family
    session2 = client.post(
        "/api/v1/auth/login",
        json={"identifier": "rot@guntur.in", "password": "StrongPassword123!"},
    ).json()
    other_user = _register_account(
        client, email="other@guntur.in", phone="+919848033334", org="Other Mill"
    )

    rt1 = reg["refreshToken"]
    rot1 = client.post("/api/v1/auth/refresh", json={"refreshToken": rt1})
    assert rot1.status_code == 200
    rt2 = rot1.json()["refreshToken"]
    assert rt2 != rt1

    # Reusing rt1 revokes rt1/rt2 family
    reuse = client.post("/api/v1/auth/refresh", json={"refreshToken": rt1})
    assert reuse.status_code == 401
    assert reuse.json()["code"] == "REFRESH_TOKEN_REUSE_DETECTED"

    # rt2 in same family is now revoked
    after_revocation = client.post("/api/v1/auth/refresh", json={"refreshToken": rt2})
    assert after_revocation.status_code == 401

    # Unrelated session2 for same user and other_user session remain valid
    s2_refresh = client.post(
        "/api/v1/auth/refresh", json={"refreshToken": session2["refreshToken"]}
    )
    assert s2_refresh.status_code == 200
    other_refresh = client.post(
        "/api/v1/auth/refresh", json={"refreshToken": other_user["refreshToken"]}
    )
    assert other_refresh.status_code == 200


def test_cookie_csrf_origin_check(client: TestClient) -> None:
    _register_account(
        client, email="csrf@guntur.in", phone="+919848033399", org="CSRF Mill"
    )
    evil = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "https://evil.example.com"},
    )
    assert evil.status_code == 403
    assert evil.json()["code"] == "CSRF_ORIGIN_MISMATCH"


def test_logout_revokes_session(client: TestClient) -> None:
    reg = _register_account(
        client, email="out@guntur.in", phone="+919848044444", org="Coastal Works"
    )
    rt = reg["refreshToken"]
    out = client.post("/api/v1/auth/logout", json={"refreshToken": rt})
    assert out.status_code == 200

    refresh_after = client.post("/api/v1/auth/refresh", json={"refreshToken": rt})
    assert refresh_after.status_code == 401


def test_business_ownership_and_wrong_role_isolation(client: TestClient) -> None:
    biz_a = _register_account(
        client, email="a@guntur.in", phone="+919848055555", org="Business A"
    )
    biz_b = _register_account(
        client, email="b@guntur.in", phone="+919848066666", org="Business B"
    )
    trn = _register_account(
        client,
        account_type="transporter",
        email="trn@guntur.in",
        phone="+919848055556",
        org="Krishna Fleet",
    )
    drv = _register_account(
        client,
        account_type="driver",
        email="drv@guntur.in",
        phone="+919848055557",
        org="DL-AP07-2026",
    )

    token_a = biz_a["accessToken"]
    token_b = biz_b["accessToken"]
    token_trn = trn["accessToken"]
    token_drv = drv["accessToken"]

    b_profile = client.get(
        "/api/v1/businesses/me",
        headers={"Authorization": f"Bearer {token_b}"},
    ).json()

    # Cross-business IDOR blocked
    assert (
        client.get(
            f"/api/v1/businesses/{b_profile['id']}",
            headers={"Authorization": f"Bearer {token_a}"},
        ).status_code
        == 403
    )

    # Wrong-role checks across all 3 roles
    assert (
        client.get(
            "/api/v1/transporters/me",
            headers={"Authorization": f"Bearer {token_a}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/businesses/me",
            headers={"Authorization": f"Bearer {token_trn}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/drivers/me",
            headers={"Authorization": f"Bearer {token_trn}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/transporters/me",
            headers={"Authorization": f"Bearer {token_drv}"},
        ).status_code
        == 403
    )


def test_change_password_and_reset_token_single_use(client: TestClient) -> None:
    reg = _register_account(
        client, email="rst@guntur.in", phone="+919848077777", org="Reset Mill"
    )
    token = reg["accessToken"]

    # Wrong current password rejected
    bad_cp = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"currentPassword": "WrongPassword!", "newPassword": "UpdatedPassword1!"},
    )
    assert bad_cp.status_code == 400

    # Valid change password succeeds
    ok_cp = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "currentPassword": "StrongPassword123!",
            "newPassword": "UpdatedPassword1!",
        },
    )
    assert ok_cp.status_code == 200

    # Forgot password returns identical 200 shape for unknown email (anti-enumeration)
    unknown_forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"identifier": "nobody@guntur.in"},
    )
    assert unknown_forgot.status_code == 200
    assert unknown_forgot.json()["resetTokenPreview"] is None

    # Valid forgot password -> reset -> reuse rejected
    forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"identifier": "rst@guntur.in"},
    )
    assert forgot.status_code == 200
    reset_token = forgot.json()["resetTokenPreview"]
    assert reset_token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "newPassword": "NewPassword999!"},
    )
    assert reset.status_code == 200

    reuse_reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "newPassword": "AnotherPassword999!"},
    )
    assert reuse_reset.status_code == 400
    assert reuse_reset.json()["code"] == "INVALID_RESET_TOKEN"

    login_new = client.post(
        "/api/v1/auth/login",
        json={"identifier": "rst@guntur.in", "password": "NewPassword999!"},
    )
    assert login_new.status_code == 200
