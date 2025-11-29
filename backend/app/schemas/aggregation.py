from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class MetricStatistics(BaseModel):
    """Statistics for a single metric."""
    min: Optional[float] = None
    max: Optional[float] = None
    avg: Optional[float] = None
    count: int = 0


class DeviceMetricsSummary(BaseModel):
    """Summary of metrics for a single device."""
    device_id: str
    device_name: str
    last_seen_at: datetime

    # CPU metrics
    cpu_usage_avg: Optional[float] = None
    cpu_temperature_max: Optional[float] = None
    cpu_throttle_count: int = 0

    # Memory metrics
    ram_usage_avg: Optional[float] = None
    ram_total_gb: Optional[float] = None
    memory_pressure_count: int = 0

    # Battery metrics (if applicable)
    battery_avg_percent: Optional[float] = None
    battery_has_issues: bool = False

    # Disk metrics
    disk_health_issues: int = 0
    disk_temperature_max: Optional[float] = None
    disk_power_on_hours_max: Optional[int] = None

    # Network metrics
    network_errors_total: int = 0
    network_drops_total: int = 0

    # Classification
    needs_replacement: bool = False
    replacement_score: int = 0


class AggregatedMetricsResponse(BaseModel):
    """Aggregated metrics across the fleet."""
    time_period_start: datetime
    time_period_end: datetime
    total_devices: int
    active_devices: int

    # CPU aggregates
    cpu_usage: MetricStatistics
    cpu_temperature: MetricStatistics
    devices_with_cpu_throttling: int = 0

    # Memory aggregates
    memory_usage: MetricStatistics
    devices_with_memory_pressure: int = 0

    # Battery aggregates
    devices_with_battery: int = 0
    battery_health: MetricStatistics
    devices_with_battery_issues: int = 0

    # Disk aggregates
    total_disks_monitored: int = 0
    disks_with_smart_warnings: int = 0
    avg_disk_power_on_hours: Optional[float] = None

    # Network aggregates
    total_network_errors: int = 0
    total_network_drops: int = 0


class FleetSummaryResponse(BaseModel):
    """High-level fleet summary."""
    total_devices: int
    active_devices: int
    inactive_devices: int

    # Health overview
    healthy_devices: int
    warning_devices: int
    critical_devices: int

    # Classification summary
    devices_needing_replacement: int
    replacement_threshold_percent: float
    current_replacement_percent: float
    threshold_exceeded: bool

    # Recent activity
    devices_seen_last_hour: int
    devices_seen_last_24h: int
    last_telemetry_received: Optional[datetime] = None

    # Device breakdown by platform
    platform_breakdown: dict[str, int] = Field(default_factory=dict)
