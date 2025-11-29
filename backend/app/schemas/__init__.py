from app.schemas.device import DeviceCreate, DeviceResponse, DeviceListResponse, DeviceWithClassification
from app.schemas.telemetry import (
    TelemetryPackageCreate,
    TelemetryPackageResponse,
    SystemTelemetrySchema,
    CpuTelemetrySchema,
    MemoryTelemetrySchema,
    BatteryTelemetrySchema,
    SmartTelemetrySchema,
    NetworkTelemetrySchema,
)
from app.schemas.classification import (
    ClassificationResultResponse,
    ClassificationConfigSchema,
    ClassificationConfigUpdate,
    FleetStatusResponse,
)
from app.schemas.aggregation import (
    AggregatedMetricsResponse,
    DeviceMetricsSummary,
    FleetSummaryResponse,
)

__all__ = [
    "DeviceCreate",
    "DeviceResponse",
    "DeviceListResponse",
    "DeviceWithClassification",
    "TelemetryPackageCreate",
    "TelemetryPackageResponse",
    "SystemTelemetrySchema",
    "CpuTelemetrySchema",
    "MemoryTelemetrySchema",
    "BatteryTelemetrySchema",
    "SmartTelemetrySchema",
    "NetworkTelemetrySchema",
    "ClassificationResultResponse",
    "ClassificationConfigSchema",
    "ClassificationConfigUpdate",
    "FleetStatusResponse",
    "AggregatedMetricsResponse",
    "DeviceMetricsSummary",
    "FleetSummaryResponse",
]
