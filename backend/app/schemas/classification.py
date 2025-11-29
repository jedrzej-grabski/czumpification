from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ClassificationResultResponse(BaseModel):
    """Response schema for classification results."""
    id: str
    device_id: str
    needs_replacement: bool
    confidence_score: Optional[float] = None
    replacement_score: int
    factors: Optional[dict] = None
    classified_at: datetime
    classifier_version: Optional[str] = None

    class Config:
        from_attributes = True


class ClassificationConfigSchema(BaseModel):
    """Schema for classification configuration."""
    id: str
    replacement_threshold_percent: float
    weight_battery_health: float
    weight_disk_health: float
    weight_cpu_performance: float
    weight_memory_pressure: float
    weight_device_age: float
    battery_critical_percent: float
    disk_power_on_hours_warning: int
    cpu_throttle_frequency_percent: float
    memory_pressure_frequency_percent: float
    notification_enabled: bool
    notification_email: Optional[str] = None
    notification_webhook_url: Optional[str] = None
    updated_at: datetime

    class Config:
        from_attributes = True


class ClassificationConfigUpdate(BaseModel):
    """Schema for updating classification configuration."""
    replacement_threshold_percent: Optional[float] = None
    weight_battery_health: Optional[float] = None
    weight_disk_health: Optional[float] = None
    weight_cpu_performance: Optional[float] = None
    weight_memory_pressure: Optional[float] = None
    weight_device_age: Optional[float] = None
    battery_critical_percent: Optional[float] = None
    disk_power_on_hours_warning: Optional[int] = None
    cpu_throttle_frequency_percent: Optional[float] = None
    memory_pressure_frequency_percent: Optional[float] = None
    notification_enabled: Optional[bool] = None
    notification_email: Optional[str] = None
    notification_webhook_url: Optional[str] = None


class FleetStatusResponse(BaseModel):
    """Response schema for fleet classification status."""
    total_devices: int
    active_devices: int
    devices_needing_replacement: int
    replacement_percentage: float
    threshold_percentage: float
    threshold_exceeded: bool
    last_classification_run: Optional[datetime] = None
