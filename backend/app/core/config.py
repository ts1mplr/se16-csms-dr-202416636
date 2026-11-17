from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env nằm ở thư mục gốc dự án (d:\csms\.env) khi chạy local;
# trong Docker các biến được truyền qua environment.
_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_ROOT_ENV, ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    PROJECT_NAME: str = "Charging Station Management System"
    API_PREFIX: str = "/api"

    DATABASE_URL: str = "postgresql+asyncpg://csms:csms@localhost:5432/csms"
    REDIS_URL: str = "redis://localhost:6379/0"

    SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Danh sách origin, phân tách bằng dấu phẩy
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://localhost:8080"

    # Tài khoản admin được tạo tự động khi khởi động nếu chưa tồn tại
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin12345"
    SEED_DEMO_DATA: bool = True

    # Mô phỏng sạc: công suất trụ (kW) và hệ số tăng tốc thời gian
    # (60 => 1 phút thực tế được tính như 1 giờ sạc, tiện cho demo)
    CHARGER_POWER_KW: float = 22.0
    SIMULATION_SPEED: float = 60.0

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
