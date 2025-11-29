from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class BatteryData(BaseModel):
    """Battery status data."""
    timestamp: datetime
    percent: float
    power_plugged: bool
    seconds_left: Optional[int] = None
    is_charging: bool
    is_full: bool
    is_critical: bool


class SmartHealthIndicator(BaseModel):
    """SMART attribute health indicator."""
    value: Optional[int] = None
    worst: Optional[int] = None
    threshold: Optional[int] = None
    raw_value: Optional[int] = None


class SmartData(BaseModel):
    """SMART data for a single drive."""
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
    health_indicators: dict[str, SmartHealthIndicator] = Field(default_factory=dict)
    nvme_percentage_used: Optional[int] = None
    nvme_available_spare: Optional[int] = None
    nvme_available_spare_threshold: Optional[int] = None
    nvme_media_errors: Optional[int] = None
    is_ssd: Optional[bool] = None
    is_nvme: bool = False


class LoadAverage(BaseModel):
    """System load average."""
    min_1: float = Field(alias="1min")
    min_5: float = Field(alias="5min")
    min_15: float = Field(alias="15min")

    class Config:
        populate_by_name = True


class CpuData(BaseModel):
    """CPU information and usage."""
    timestamp: datetime
    physical_cores: Optional[int] = None
    logical_cores: Optional[int] = None
    frequency_current_mhz: Optional[float] = None
    frequency_min_mhz: Optional[float] = None
    frequency_max_mhz: Optional[float] = None
    usage_percent: float
    usage_per_core: list[float] = Field(default_factory=list)
    user_percent: float
    system_percent: float
    idle_percent: float
    iowait_percent: Optional[float] = None
    temperature_celsius: Optional[float] = None
    load_average: Optional[LoadAverage] = None
    is_throttled: bool = False
    is_high_load: bool = False
    is_overheating: bool = False


class MemoryData(BaseModel):
    """RAM and swap memory information."""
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


class SystemData(BaseModel):
    """General system information."""
    timestamp: datetime
    hostname: str
    platform: str
    platform_version: str
    platform_release: str
    architecture: str
    processor: Optional[str] = None
    python_version: str
    boot_time: datetime
    uptime_seconds: int
    uptime_days: float
    users_logged_in: int


class NetworkInterface(BaseModel):
    """Network interface information."""
    name: str
    is_up: bool
    speed_mbps: Optional[int] = None
    mtu: Optional[int] = None
    addresses: list[dict] = Field(default_factory=list)


class NetworkData(BaseModel):
    """Network information."""
    timestamp: datetime
    bytes_sent: int
    bytes_recv: int
    packets_sent: int
    packets_recv: int
    errors_in: int
    errors_out: int
    drops_in: int
    drops_out: int
    interfaces: list[NetworkInterface] = Field(default_factory=list)
    has_errors: bool = False
    has_drops: bool = False


class TelemetryPackage(BaseModel):
    """Complete telemetry package sent to the server."""
    device_id: str
    device_name: str
    collected_at: datetime
    system: Optional[SystemData] = None
    cpu: Optional[CpuData] = None
    memory: Optional[MemoryData] = None
    battery: Optional[BatteryData] = None
    smart: Optional[list[SmartData]] = None
    network: Optional[NetworkData] = None
