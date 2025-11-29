from pydantic_settings import BaseSettings
from pydantic import Field
import uuid
import platform
import socket


def get_default_device_id() -> str:
    """Generate a unique device ID based on machine characteristics."""
    hostname = socket.gethostname()
    machine_id = platform.node()
    return f"{hostname}-{machine_id}-{uuid.getnode()}"


class Settings(BaseSettings):
    """Configuration for the telemetry collector."""

    backend_url: str = Field(
        default="http://localhost:8000",
        description="URL of the backend server"
    )
    device_id: str = Field(
        default_factory=get_default_device_id,
        description="Unique identifier for this device"
    )
    device_name: str = Field(
        default_factory=socket.gethostname,
        description="Human-readable device name"
    )
    collection_interval: int = Field(
        default=300,
        description="Interval in seconds between telemetry collections"
    )
    api_key: str = Field(
        default="",
        description="API key for authentication with backend"
    )

    class Config:
        env_prefix = ""
        env_file = ".env"
        case_sensitive = False


settings = Settings()
