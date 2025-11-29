from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class SystemTelemetrySchema(BaseModel):
    """System telemetry data schema."""
    timestamp: datetime
    hostname: Optional[str] = None
    platform: Optional[str] = None
    platform_version: Optional[str] = None
    platform_release: Optional[str] = None
    architecture: Optional[str] = None
    processor: Optional[str] = None
    python_version: Optional[str] = None
    boot_time: Optional[datetime] = None
    uptime_seconds: Optional[int] = None
    uptime_days: Optional[float] = None
    users_logged_in: Optional[int] = None

    class Config:
        from_attributes = True


class LoadAverageSchema(BaseModel):
    """Load average schema."""
    min_1: float = Field(alias="1min")
    min_5: float = Field(alias="5min")
    min_15: float = Field(alias="15min")

    class Config:
        populate_by_name = True


class CpuTelemetrySchema(BaseModel):
    """CPU telemetry data schema."""
    timestamp: datetime
    physical_cores: Optional[int] = None
    logical_cores: Optional[int] = None
    frequency_current_mhz: Optional[float] = None
    frequency_min_mhz: Optional[float] = None
    frequency_max_mhz: Optional[float] = None
    usage_percent: float
    usage_per_core: Optional[list[float]] = None
    user_percent: float
    system_percent: float
    idle_percent: float
    iowait_percent: Optional[float] = None
    temperature_celsius: Optional[float] = None
    load_average: Optional[LoadAverageSchema] = None
    is_throttled: bool = False
    is_high_load: bool = False
    is_overheating: bool = False

    class Config:
        from_attributes = True


class MemoryTelemetrySchema(BaseModel):
    """Memory telemetry data schema."""
    timestamp: datetime
    ram_total_bytes: int
    ram_available_bytes: int
    ram_used_bytes: int
    ram_percent_used: float
    ram_cached_bytes: Optional[int] = None
    ram_buffers_bytes: Optional[int] = None
    swap_total_bytes: int
    swap_used_bytes: int
    swap_free_bytes: int
    swap_percent_used: float
    swap_sin_bytes: int
    swap_sout_bytes: int
    is_memory_pressure: bool = False
    is_swap_heavy: bool = False

    class Config:
        from_attributes = True


class BatteryTelemetrySchema(BaseModel):
    """Battery telemetry data schema."""
    timestamp: datetime
    percent: float
    power_plugged: bool
    seconds_left: Optional[int] = None
    is_charging: bool
    is_full: bool
    is_critical: bool

    class Config:
        from_attributes = True


class SmartHealthIndicatorSchema(BaseModel):
    """SMART health indicator schema."""
    value: Optional[int] = None
    worst: Optional[int] = None
    threshold: Optional[int] = None
    raw_value: Optional[int] = None


class SmartTelemetrySchema(BaseModel):
    """SMART disk telemetry data schema."""
    timestamp: datetime
    device: str
    model: str
    serial: str
    firmware: str
    capacity_bytes: Optional[int] = None
    smart_passed: Optional[bool] = None
    temperature_celsius: Optional[float] = None
    power_on_hours: Optional[int] = None
    power_cycle_count: Optional[int] = None
    health_indicators: Optional[dict[str, SmartHealthIndicatorSchema]] = None
    nvme_percentage_used: Optional[int] = None
    nvme_available_spare: Optional[int] = None
    nvme_available_spare_threshold: Optional[int] = None
    nvme_media_errors: Optional[int] = None
    is_ssd: Optional[bool] = None
    is_nvme: bool = False

    class Config:
        from_attributes = True


class NetworkInterfaceSchema(BaseModel):
    """Network interface schema."""
    name: str
    is_up: bool
    speed_mbps: Optional[int] = None
    mtu: Optional[int] = None
    addresses: list[dict] = Field(default_factory=list)


class NetworkTelemetrySchema(BaseModel):
    """Network telemetry data schema."""
    timestamp: datetime
    bytes_sent: int
    bytes_recv: int
    packets_sent: int
    packets_recv: int
    errors_in: int
    errors_out: int
    drops_in: int
    drops_out: int
    interfaces: Optional[list[NetworkInterfaceSchema]] = None
    has_errors: bool = False
    has_drops: bool = False

    class Config:
        from_attributes = True


class TelemetryPackageCreate(BaseModel):
    """Schema for creating a telemetry package."""
    device_id: str
    device_name: str
    collected_at: datetime
    system: Optional[SystemTelemetrySchema] = None
    cpu: Optional[CpuTelemetrySchema] = None
    memory: Optional[MemoryTelemetrySchema] = None
    battery: Optional[BatteryTelemetrySchema] = None
    smart: Optional[list[SmartTelemetrySchema]] = None
    network: Optional[NetworkTelemetrySchema] = None


class TelemetryPackageResponse(BaseModel):
    """Response schema for telemetry package."""
    id: str
    device_id: str
    collected_at: datetime
    received_at: datetime

    class Config:
        from_attributes = True
