import logging
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.models.station import ChargingStation, Connector, ConnectorStatus
from app.models.user import User

logger = logging.getLogger(__name__)


async def seed_initial_data(db: AsyncSession) -> None:
    """Seed sample users, charging stations, and connectors if the database is empty."""
    station_count = await db.scalar(select(func.count()).select_from(ChargingStation))
    user_count = await db.scalar(select(func.count()).select_from(User))

    if (station_count or 0) > 0 or (user_count or 0) > 0:
        return

    logger.info("Seeding initial demo data for CSMS...")

    demo_users = [
        User(
            username="demo",
            hashed_password=get_password_hash("demo123"),
            balance=500000.0,
        ),
        User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            balance=1000000.0,
        ),
    ]
    db.add_all(demo_users)

    sample_stations = [
        ChargingStation(
            station_name="Trạm sạc Vincom Center Bà Triệu - Trụ 01",
            location_name="191 Bà Triệu, Lê Đại Hành, Hai Bà Trưng, Hà Nội",
            latitude=21.0116,
            longitude=105.8496,
            connectors=[
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=3858.0),
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=3858.0),
            ],
        ),
        ChargingStation(
            station_name="Trạm sạc Vinhomes Times City - Trụ 02",
            location_name="458 Minh Khai, Vĩnh Tuy, Hai Bà Trưng, Hà Nội",
            latitude=20.9949,
            longitude=105.8682,
            connectors=[
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=3858.0),
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=4200.0),
                Connector(status=ConnectorStatus.MAINTENANCE, price_per_kwh=3858.0),
            ],
        ),
        ChargingStation(
            station_name="Trạm sạc Vinhomes Royal City - Trụ 03",
            location_name="72A Nguyễn Trãi, Thượng Đình, Thanh Xuân, Hà Nội",
            latitude=21.0028,
            longitude=105.8152,
            connectors=[
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=3858.0),
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=3858.0),
            ],
        ),
        ChargingStation(
            station_name="Trạm sạc Landmark 81 - Trụ 01",
            location_name="720A Điện Biên Phủ, Vinhomes Tân Cảng, Bình Thạnh, TP.HCM",
            latitude=10.7950,
            longitude=106.7218,
            connectors=[
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=3858.0),
                Connector(status=ConnectorStatus.AVAILABLE, price_per_kwh=4500.0),
            ],
        ),
    ]
    db.add_all(sample_stations)
    await db.commit()
    logger.info("Initial CSMS demo data seeded successfully.")
