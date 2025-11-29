from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class DeviceCreate(BaseModel):
    """Schema for creating/registering a new device."""
    device_id: str = Field(..., description="Unique device identifier")
    device_name: str = Field(..., description="Human-readable device name")
    hostname: Optional[str] = None
    platform: Optional[str] = None
    platform_version: Optional[str] = None
    architecture: Optional[str] = None
    processor: Optional[str] = None


class DeviceResponse(BaseModel):
    """Schema for device responses."""
    id: str
    device_id: str
    device_name: str
    hostname: Optional[str] = None
    platform: Optional[str] = None
    platform_version: Optional[str] = None
    architecture: Optional[str] = None
    processor: Optional[str] = None
    is_active: bool
    first_seen_at: datetime
    last_seen_at: datetime

    class Config:
        from_attributes = True


class DeviceWithClassification(DeviceResponse):
    """Device response including classification status."""
    needs_replacement: bool = False
    replacement_score: int = 0
    last_classified_at: Optional[datetime] = None


class DeviceListResponse(BaseModel):
    """Response for listing devices."""
    devices: list[DeviceResponse]
    total: int
    page: int
    page_size: int
