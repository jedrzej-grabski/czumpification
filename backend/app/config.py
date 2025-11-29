from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Application configuration."""

    # Database
    database_url: str = Field(
        default="postgresql://czump:czump_secret@localhost:5432/czump_telemetry",
        description="PostgreSQL connection URL"
    )

    # API
    api_v1_prefix: str = "/api/v1"
    secret_key: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for API authentication"
    )

    # Classification settings
    replacement_threshold_percent: float = Field(
        default=30.0,
        description="Percentage of fleet that triggers replacement notification"
    )

    # CORS
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="Allowed CORS origins"
    )

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
