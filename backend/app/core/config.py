"""Cấu hình ứng dụng (Pydantic Settings).

``settings`` là một thực thể duy nhất được tạo ở cấp module — tương đương cách
Spring Boot dựng một ``@ConfigurationProperties`` bean. Trong FastAPI không cần
tự viết ``getInstance()``: module Python chỉ nạp đúng một lần.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = "postgresql+asyncpg://csms:csms@localhost:5433/csms"
    jwt_secret: str = "dev-secret-doi-khi-chay-that"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    tick_interval_seconds: int = 5
    cors_origins: str = "http://localhost:5174,http://localhost:5173"
    admin_username: str = "admin"
    admin_password: str = "admin123"
    demo_username: str = "user"
    demo_password: str = "123456"

    # Quy tắc nghiệp vụ có thể tinh chỉnh qua biến môi trường
    min_reservation_minutes: int = 15
    max_reservation_hours: int = 24
    gateway_url: str = "http://localhost:8090"
    gateway_secret: str = "local-demo-only"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Bản duy nhất của ``Settings`` cho mỗi tiến trình.

    Trong FastAPI, dependency injection dùng ``Depends(get_settings)`` để có thể
    ghi đè trong test; ``lru_cache`` bảo đảm cùng một thực thể.
    """
    return Settings()


settings = get_settings()

__all__ = ["Settings", "get_settings", "settings"]
