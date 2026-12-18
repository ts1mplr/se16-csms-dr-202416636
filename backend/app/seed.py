"""Khởi tạo dữ liệu mẫu (seed) idempotent khi backend khởi động."""

from decimal import Decimal

from .core.config import settings
from .db import queries, transaction
from .models import Charger, Station
from .security import hash_password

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
    {
        "address": "Trạm sạc Lotte Center – 54 Liễu Giai, Ba Đình, Hà Nội",
        "lat": Decimal("21.032200"),
        "lon": Decimal("105.812600"),
        "price_per_hour": Decimal("45000.00"),
        "chargers": ("LC-01", "LC-02", "LC-03", "LC-04"),
    },
    {
        "address": "Trạm sạc Vincom Bà Triệu – 191 Bà Triệu, Hai Bà Trưng, Hà Nội",
        "lat": Decimal("21.011400"),
        "lon": Decimal("105.849200"),
        "price_per_hour": Decimal("38000.00"),
        "chargers": ("BT-01", "BT-02"),
    },
    {
        "address": "Trạm sạc Aeon Mall Long Biên – 27 Cổ Linh, Long Biên, Hà Nội",
        "lat": Decimal("21.026800"),
        "lon": Decimal("105.897500"),
        "price_per_hour": Decimal("32000.00"),
        "chargers": ("LB-01", "LB-02", "LB-03"),
    },
    {
        "address": "Trạm sạc Aeon Mall Hà Đông – Dương Nội, Hà Đông, Hà Nội",
        "lat": Decimal("20.990100"),
        "lon": Decimal("105.751800"),
        "price_per_hour": Decimal("30000.00"),
        "chargers": ("HD-01", "HD-02", "HD-03"),
    },
    {
        "address": "Trạm sạc Cầu Giấy – 241 Xuân Thủy, Cầu Giấy, Hà Nội",
        "lat": Decimal("21.036500"),
        "lon": Decimal("105.782400"),
        "price_per_hour": Decimal("35000.00"),
        "chargers": ("CG-01", "CG-02"),
    },
    {
        "address": "Trạm sạc Mỹ Đình – 18 Lê Đức Thọ, Nam Từ Liêm, Hà Nội",
        "lat": Decimal("21.028900"),
        "lon": Decimal("105.764200"),
        "price_per_hour": Decimal("36000.00"),
        "chargers": ("MD-01", "MD-02", "MD-03"),
    },
    {
        "address": "Trạm sạc Đống Đa – 2 Chùa Bộc, Đống Đa, Hà Nội",
        "lat": Decimal("21.007800"),
        "lon": Decimal("105.826800"),
        "price_per_hour": Decimal("33000.00"),
        "chargers": ("DD-01", "DD-02"),
    },
    {
        "address": "Trạm sạc Hoàn Kiếm – 23 Phan Chu Trinh, Hoàn Kiếm, Hà Nội",
        "lat": Decimal("21.023100"),
        "lon": Decimal("105.855900"),
        "price_per_hour": Decimal("50000.00"),
        "chargers": ("HK-01", "HK-02"),
    },
    {
        "address": "Trạm sạc Linh Đàm – KĐT Linh Đàm, Hoàng Mai, Hà Nội",
        "lat": Decimal("20.963400"),
        "lon": Decimal("105.827100"),
        "price_per_hour": Decimal("28000.00"),
        "chargers": ("LD-01", "LD-02", "LD-03"),
    },
    {
        "address": "Trạm sạc Ocean Park – Đa Tốn, Gia Lâm, Hà Nội",
        "lat": Decimal("20.991200"),
        "lon": Decimal("105.943800"),
        "price_per_hour": Decimal("30000.00"),
        "chargers": ("OP-01", "OP-02", "OP-03", "OP-04"),
    },
)


def _seed_accounts() -> tuple[dict, ...]:
    return (
        {
            "username": settings.admin_username,
            "password": settings.admin_password,
            "is_admin": True,
            "balance": Decimal("5000000"),
        },
        {
            "username": settings.demo_username,
            "password": settings.demo_password,
            "is_admin": False,
            "balance": Decimal("1000000"),
        },
        {
            "username": "user2",
            "password": settings.demo_password,
            "is_admin": False,
            "balance": Decimal("500000"),
        },
    )


async def seed_all(db) -> None:
    """Seed idempotent: chạy lại nhiều lần không nhân đôi dữ liệu."""
    seen_usernames: set[str] = set()

    async with transaction(db):
        for account in _seed_accounts():
            username = account["username"]
            if username in seen_usernames:
                continue
            seen_usernames.add(username)
            if not await queries.users.username_exists(db, username):
                account_row = await queries.users.create_user(
                    db,
                    username=username,
                    password_hash=hash_password(account["password"]),
                    is_admin=account["is_admin"],
                    balance=Decimal(0),
                )
                await db.flush()
                queries.payments.record(db, account_row, "opening", account["balance"])
        await db.flush()

        # Preserve operator edits and deletions across restarts.
        if await queries.stations.count_stations(db):
            return
        for spec in SEED_STATIONS:
            station: Station | None = await queries.stations.get_station_by_address(
                db, spec["address"]
            )
            if station is None:
                station = await queries.stations.create_station(
                    db,
                    address=spec["address"],
                    lat=spec["lat"],
                    lon=spec["lon"],
                    price_per_hour=spec["price_per_hour"],
                )
                await db.flush()

            existing_codes = await queries.chargers.list_charger_codes_by_station(
                db, station.id
            )
            for code in spec["chargers"]:
                if code not in existing_codes:
                    await queries.chargers.create_charger(
                        db, station_id=station.id, code=code, status="available"
                    )


__all__ = ["SEED_STATIONS", "seed_all"]
