import logging
from decimal import Decimal

from sqlalchemy import func, select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import ChargingStation, Connector, ConnectorStatus, User

logger = logging.getLogger(__name__)

DEMO_STATIONS = [
    ("Trạm sạc Vincom Bà Triệu - Trụ 01", "191 Bà Triệu, Hai Bà Trưng, Hà Nội", 21.0114, 105.8493, [3858, 3858]),
    ("Trạm sạc Landmark 81 - Trụ 01", "720A Điện Biên Phủ, Bình Thạnh, TP.HCM", 10.7952, 106.7218, [4200, 4200, 3500]),
    ("Trạm sạc Sân bay Đà Nẵng - Trụ 01", "Hải Châu, Đà Nẵng", 16.0544, 108.2022, [3858]),
]


async def seed() -> None:
    async with SessionLocal() as db:
        admin = await db.scalar(select(User).where(User.username == settings.ADMIN_USERNAME))
        if admin is None:
            db.add(
                User(
                    username=settings.ADMIN_USERNAME,
                    hashed_password=hash_password(settings.ADMIN_PASSWORD),
                    balance=Decimal("0"),
                    is_admin=True,
                )
            )
            logger.info("Đã tạo tài khoản admin '%s'", settings.ADMIN_USERNAME)

        if settings.SEED_DEMO_DATA:
            count = await db.scalar(select(func.count(ChargingStation.station_id)))
            if not count:
                for name, loc, lat, lng, prices in DEMO_STATIONS:
                    db.add(
                        ChargingStation(
                            station_name=name,
                            location_name=loc,
                            latitude=lat,
                            longitude=lng,
                            connectors=[
                                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=Decimal(p))
                                for p in prices
                            ],
                        )
                    )
        await db.commit()
