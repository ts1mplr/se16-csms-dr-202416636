"""Script CLI khởi tạo bảng và seed dữ liệu mẫu (idempotent).

Chạy từ thư mục ``backend/``:
    python -m app.init_db
"""

import asyncio
import logging

from .db import AsyncSessionLocal, engine
from .db.session import create_all
from .seed import seed_all

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("csms.init_db")


async def run_init(*, seed: bool = True) -> None:
    """Tạo toàn bộ bảng theo SQLAlchemy metadata và tuỳ chọn seed dữ liệu mẫu."""
    try:
        await create_all()
        if seed:
            async with AsyncSessionLocal() as db:
                await seed_all(db)
        logger.info("Khởi tạo database%s thành công.", " và seed dữ liệu" if seed else "")
    finally:
        await engine.dispose()


def main() -> None:
    asyncio.run(run_init(seed=True))


if __name__ == "__main__":
    main()
