import os
from dataclasses import dataclass, field


def _parse_cors_origins(raw: str) -> list[str]:
    if raw.strip() == "*":
        return ["*"]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@dataclass(frozen=True)
class Settings:
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "Charging Station Management System (CSMS)")
    VERSION: str = os.getenv("VERSION", "1.0.0")
    API_PREFIX: str = os.getenv("API_PREFIX", "/api")

    # PostgreSQL (asyncpg)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/csms",
    )

    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    STATION_CACHE_TTL: int = int(os.getenv("STATION_CACHE_TTL", "60"))

    # JWT Security
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY",
        "csms-super-secret-jwt-key-change-in-production-2026",
    )
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    # Charging Simulation Settings
    # Default charging power in kW (used to estimate energy if not manually provided)
    DEFAULT_CHARGING_POWER_KW: float = float(os.getenv("DEFAULT_CHARGING_POWER_KW", "60.0"))
    # Simulation time multiplier (e.g. 60.0 means 1 real second = 1 simulated minute for demo convenience)
    SIMULATION_SPEED_MULTIPLIER: float = float(os.getenv("SIMULATION_SPEED_MULTIPLIER", "60.0"))

    # Seed initial demo data on startup
    SEED_DATA: bool = os.getenv("SEED_DATA", "true").lower() in ("1", "true", "yes")

    # CORS
    CORS_ORIGINS: list[str] = field(
        default_factory=lambda: _parse_cors_origins(os.getenv("CORS_ORIGINS", "*"))
    )


settings = Settings()
