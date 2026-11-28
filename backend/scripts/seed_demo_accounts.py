"""Idempotently seed one demo login account per role in PostgreSQL."""

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.profile import Business, BusinessMember, DriverProfile, TransporterProfile
from app.models.user import User, UserRole, UserRoleAssignment, VerificationStatus

DEMO_PASSWORD = "Password123!"

DEMO_ACCOUNTS = [
    {
        "role": UserRole.BUSINESS.value,
        "full_name": "Ramesh Naidu",
        "email": "ramesh@gunturspices.in",
        "phone": "+919848011223",
        "org": "Sri Lakshmi Chilli & Spice Traders",
        "town": "Guntur",
    },
    {
        "role": UserRole.TRANSPORTER.value,
        "full_name": "Srinivas Rao",
        "email": "srinivas@krishnafleet.in",
        "phone": "+919848044556",
        "org": "Krishna Valley Fleet Operators",
        "town": "Guntur",
    },
    {
        "role": UserRole.DRIVER.value,
        "full_name": "Venkatesh Babu",
        "email": "venkatesh@driver.ruralfreight.in",
        "phone": "+919701277889",
        "org": "AP07-2021-004821",
        "town": "Tenali",
    },
    {
        "role": UserRole.ADMIN.value,
        "full_name": "Lokesh Ravada",
        "email": "admin@ruralfreight.in",
        "phone": "+919000000001",
        "org": "RuralFreight Operations",
        "town": "Vijayawada",
    },
]


def seed_demo_accounts() -> None:
    db = SessionLocal()
    try:
        for item in DEMO_ACCOUNTS:
            existing = db.scalar(select(User).where(User.email == item["email"]))
            if existing is not None:
                print(f"Exists: {item['role']} -> {item['email']}")
                continue

            user = User(
                full_name=item["full_name"],
                email=item["email"],
                phone=item["phone"],
                password_hash=hash_password(DEMO_PASSWORD),
                role=item["role"],
                is_active=True,
                verification_status=VerificationStatus.VERIFIED.value,
            )
            db.add(user)
            db.flush()

            db.add(UserRoleAssignment(user_id=user.id, role=user.role))

            if item["role"] == UserRole.BUSINESS.value:
                biz = Business(
                    owner_user_id=user.id,
                    name=item["org"],
                    address_line=f"{item['town']} Market Road",
                    town=item["town"],
                    district="Guntur",
                    pincode="522001",
                    verified=True,
                )
                db.add(biz)
                db.flush()
                db.add(
                    BusinessMember(business_id=biz.id, user_id=user.id, member_role="owner")
                )
            elif item["role"] == UserRole.TRANSPORTER.value:
                db.add(
                    TransporterProfile(
                        user_id=user.id,
                        company_name=item["org"],
                        base_town=item["town"],
                        operating_regions="Guntur, Krishna",
                        is_available=True,
                        verified=True,
                    )
                )
            elif item["role"] == UserRole.DRIVER.value:
                db.add(
                    DriverProfile(
                        user_id=user.id,
                        license_number=item["org"],
                        home_town=item["town"],
                    )
                )

            db.commit()
            print(f"Created: {item['role']} -> {item['email']}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_accounts()
