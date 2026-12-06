from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Charger, Station, User
from .security import hash_password

SEED_USERS = (
    ("admin", "admin123", Decimal("5000000.00"), True),
    ("user", "user123", Decimal("500000.00"), False),
)

SEED_STATIONS = (
    {
        "address": "Trạm sạc Hồ Tây – 12 Thanh Niên, Tây Hồ, Hà Nội",
        "lat": Decimal("21.045500"),
        "lon": Decimal("105.823000"),
        "price_per_hour": Decimal("35000.00"),
        "chargers": ("HT-01", "HT-02", "HT-03"),
    },
    {
        "address": "Trạm sạc Keangnam – Phạm Hùng, Nam Từ Liêm, Hà Nội",
        "lat": Decimal("21.017400"),
        "lon": Decimal("105.783900"),
        "price_per_hour": Decimal("40000.00"),
        "chargers": ("KN-01", "KN-02"),
    },
    {
        "address": "Trạm sạc Times City – 458 Minh Khai, Hai Bà Trưng, Hà Nội",
        "lat": Decimal("20.994900"),
        "lon": Decimal("105.868000"),
        "price_per_hour": Decimal("30000.00"),
        "chargers": ("TC-01", "TC-02", "TC-03"),
    },
    {
        "address": "Trạm sạc Royal City – 72A Nguyễn Trãi, Thanh Xuân, Hà Nội",
        "lat": Decimal("20.997200"),
        "lon": Decimal("105.815600"),
        "price_per_hour": Decimal("25000.00"),
        "chargers": ("RC-01", "RC-02"),
    },
)


async def seed_all(db: AsyncSession) -> None:
    """Seed idempotent: chạy lại nhiều lần không nhân đôi dữ liệu."""
    for username, password, balance, is_admin in SEED_USERS:
        existing = await db.scalar(select(User.id).where(User.username == username))
        if existing is None:
            db.add(
                User(
                    username=username,
                    password_hash=hash_password(password),
                    is_admin=is_admin,
                    balance=balance,
                )
            )
    await db.flush()

    for spec in SEED_STATIONS:
        station = await db.scalar(select(Station).where(Station.address == spec["address"]))
        if station is None:
            station = Station(
                address=spec["address"],
                lat=spec["lat"],
                lon=spec["lon"],
                price_per_hour=spec["price_per_hour"],
            )
            db.add(station)
            await db.flush()

        existing_codes = set(
            (await db.scalars(select(Charger.code).where(Charger.station_id == station.id))).all()
        )
        for code in spec["chargers"]:
            if code not in existing_codes:
                db.add(Charger(station_id=station.id, code=code, status="available"))

    await db.commit()
