from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime, timedelta
from typing import Optional

from app.database import get_db
from app.models import (
    Device,
    TelemetryPackage,
    CpuTelemetry,
    MemoryTelemetry,
    BatteryTelemetry,
    SmartTelemetry,
    NetworkTelemetry,
)
from app.schemas import (
    AggregatedMetricsResponse,
    DeviceMetricsSummary,
    FleetSummaryResponse,
    MetricStatistics,
)

router = APIRouter()


@router.get("/fleet-summary", response_model=FleetSummaryResponse)
async def get_fleet_summary(db: AsyncSession = Depends(get_db)):
    """
    Get a high-level summary of the entire fleet.

    Includes device counts, health overview, and classification summary.
    """
    now = datetime.utcnow()

    # Device counts
    total_result = await db.execute(select(func.count(Device.id)))
    total_devices = total_result.scalar() or 0

    active_result = await db.execute(
        select(func.count(Device.id)).where(Device.is_active == True)
    )
    active_devices = active_result.scalar() or 0
    inactive_devices = total_devices - active_devices

    # Classification counts
    replacement_result = await db.execute(
        select(func.count(Device.id)).where(
            Device.is_active == True,
            Device.needs_replacement == True,
        )
    )
    devices_needing_replacement = replacement_result.scalar() or 0

    # Health categorization based on replacement score
    healthy_result = await db.execute(
        select(func.count(Device.id)).where(
            Device.is_active == True,
            Device.replacement_score < 30,
        )
    )
    healthy_devices = healthy_result.scalar() or 0

    warning_result = await db.execute(
        select(func.count(Device.id)).where(
            Device.is_active == True,
            Device.replacement_score >= 30,
            Device.replacement_score < 70,
        )
    )
    warning_devices = warning_result.scalar() or 0

    critical_result = await db.execute(
        select(func.count(Device.id)).where(
            Device.is_active == True,
            Device.replacement_score >= 70,
        )
    )
    critical_devices = critical_result.scalar() or 0

    # Recent activity
    hour_ago = now - timedelta(hours=1)
    day_ago = now - timedelta(hours=24)

    last_hour_result = await db.execute(
        select(func.count(Device.id)).where(Device.last_seen_at >= hour_ago)
    )
    devices_seen_last_hour = last_hour_result.scalar() or 0

    last_day_result = await db.execute(
        select(func.count(Device.id)).where(Device.last_seen_at >= day_ago)
    )
    devices_seen_last_24h = last_day_result.scalar() or 0

    # Last telemetry received
    last_telemetry_result = await db.execute(
        select(TelemetryPackage.received_at)
        .order_by(TelemetryPackage.received_at.desc())
        .limit(1)
    )
    last_telemetry = last_telemetry_result.scalar_one_or_none()

    # Platform breakdown
    platform_result = await db.execute(
        select(Device.platform, func.count(Device.id))
        .where(Device.is_active == True)
        .group_by(Device.platform)
    )
    platform_breakdown = {
        row[0] or "Unknown": row[1]
        for row in platform_result.all()
    }

    replacement_percentage = (
        (devices_needing_replacement / active_devices * 100)
        if active_devices > 0 else 0.0
    )

    return FleetSummaryResponse(
        total_devices=total_devices,
        active_devices=active_devices,
        inactive_devices=inactive_devices,
        healthy_devices=healthy_devices,
        warning_devices=warning_devices,
        critical_devices=critical_devices,
        devices_needing_replacement=devices_needing_replacement,
        replacement_threshold_percent=30.0,  # TODO: Get from config
        current_replacement_percent=round(replacement_percentage, 2),
        threshold_exceeded=replacement_percentage >= 30.0,
        devices_seen_last_hour=devices_seen_last_hour,
        devices_seen_last_24h=devices_seen_last_24h,
        last_telemetry_received=last_telemetry,
        platform_breakdown=platform_breakdown,
    )


@router.get("/metrics", response_model=AggregatedMetricsResponse)
async def get_aggregated_metrics(
    hours: int = Query(24, ge=1, le=720),
    db: AsyncSession = Depends(get_db),
):
    """
    Get aggregated metrics across all devices for a time period.

    Provides statistics on CPU, memory, battery, disk, and network across the fleet.
    """
    now = datetime.utcnow()
    start_time = now - timedelta(hours=hours)

    # Get packages in time range
    packages_subq = (
        select(TelemetryPackage.id)
        .where(TelemetryPackage.collected_at >= start_time)
        .subquery()
    )

    # Device counts
    total_result = await db.execute(select(func.count(Device.id)))
    total_devices = total_result.scalar() or 0

    active_result = await db.execute(
        select(func.count(Device.id)).where(Device.is_active == True)
    )
    active_devices = active_result.scalar() or 0

    # CPU statistics
    cpu_result = await db.execute(
        select(
            func.min(CpuTelemetry.usage_percent),
            func.max(CpuTelemetry.usage_percent),
            func.avg(CpuTelemetry.usage_percent),
            func.count(CpuTelemetry.id),
        ).where(CpuTelemetry.package_id.in_(packages_subq))
    )
    cpu_stats = cpu_result.one()

    cpu_temp_result = await db.execute(
        select(
            func.min(CpuTelemetry.temperature_celsius),
            func.max(CpuTelemetry.temperature_celsius),
            func.avg(CpuTelemetry.temperature_celsius),
            func.count(CpuTelemetry.temperature_celsius),
        ).where(
            CpuTelemetry.package_id.in_(packages_subq),
            CpuTelemetry.temperature_celsius.isnot(None),
        )
    )
    cpu_temp_stats = cpu_temp_result.one()

    throttle_result = await db.execute(
        select(func.count(CpuTelemetry.id)).where(
            CpuTelemetry.package_id.in_(packages_subq),
            CpuTelemetry.is_throttled == True,
        )
    )
    devices_with_throttling = throttle_result.scalar() or 0

    # Memory statistics
    memory_result = await db.execute(
        select(
            func.min(MemoryTelemetry.ram_percent_used),
            func.max(MemoryTelemetry.ram_percent_used),
            func.avg(MemoryTelemetry.ram_percent_used),
            func.count(MemoryTelemetry.id),
        ).where(MemoryTelemetry.package_id.in_(packages_subq))
    )
    memory_stats = memory_result.one()

    memory_pressure_result = await db.execute(
        select(func.count(MemoryTelemetry.id)).where(
            MemoryTelemetry.package_id.in_(packages_subq),
            MemoryTelemetry.is_memory_pressure == True,
        )
    )
    devices_with_memory_pressure = memory_pressure_result.scalar() or 0

    # Battery statistics
    battery_result = await db.execute(
        select(
            func.min(BatteryTelemetry.percent),
            func.max(BatteryTelemetry.percent),
            func.avg(BatteryTelemetry.percent),
            func.count(BatteryTelemetry.id),
        ).where(BatteryTelemetry.package_id.in_(packages_subq))
    )
    battery_stats = battery_result.one()

    battery_issues_result = await db.execute(
        select(func.count(BatteryTelemetry.id)).where(
            BatteryTelemetry.package_id.in_(packages_subq),
            BatteryTelemetry.is_critical == True,
        )
    )
    devices_with_battery_issues = battery_issues_result.scalar() or 0

    # Disk statistics
    disk_result = await db.execute(
        select(func.count(SmartTelemetry.id)).where(
            SmartTelemetry.package_id.in_(packages_subq)
        )
    )
    total_disks = disk_result.scalar() or 0

    smart_warnings_result = await db.execute(
        select(func.count(SmartTelemetry.id)).where(
            SmartTelemetry.package_id.in_(packages_subq),
            SmartTelemetry.smart_passed == False,
        )
    )
    disks_with_warnings = smart_warnings_result.scalar() or 0

    disk_hours_result = await db.execute(
        select(func.avg(SmartTelemetry.power_on_hours)).where(
            SmartTelemetry.package_id.in_(packages_subq),
            SmartTelemetry.power_on_hours.isnot(None),
        )
    )
    avg_disk_hours = disk_hours_result.scalar()

    # Network statistics
    network_result = await db.execute(
        select(
            func.sum(NetworkTelemetry.errors_in + NetworkTelemetry.errors_out),
            func.sum(NetworkTelemetry.drops_in + NetworkTelemetry.drops_out),
        ).where(NetworkTelemetry.package_id.in_(packages_subq))
    )
    network_stats = network_result.one()

    return AggregatedMetricsResponse(
        time_period_start=start_time,
        time_period_end=now,
        total_devices=total_devices,
        active_devices=active_devices,
        cpu_usage=MetricStatistics(
            min=cpu_stats[0],
            max=cpu_stats[1],
            avg=round(cpu_stats[2], 2) if cpu_stats[2] else None,
            count=cpu_stats[3] or 0,
        ),
        cpu_temperature=MetricStatistics(
            min=cpu_temp_stats[0],
            max=cpu_temp_stats[1],
            avg=round(cpu_temp_stats[2], 2) if cpu_temp_stats[2] else None,
            count=cpu_temp_stats[3] or 0,
        ),
        devices_with_cpu_throttling=devices_with_throttling,
        memory_usage=MetricStatistics(
            min=memory_stats[0],
            max=memory_stats[1],
            avg=round(memory_stats[2], 2) if memory_stats[2] else None,
            count=memory_stats[3] or 0,
        ),
        devices_with_memory_pressure=devices_with_memory_pressure,
        devices_with_battery=battery_stats[3] or 0,
        battery_health=MetricStatistics(
            min=battery_stats[0],
            max=battery_stats[1],
            avg=round(battery_stats[2], 2) if battery_stats[2] else None,
            count=battery_stats[3] or 0,
        ),
        devices_with_battery_issues=devices_with_battery_issues,
        total_disks_monitored=total_disks,
        disks_with_smart_warnings=disks_with_warnings,
        avg_disk_power_on_hours=round(avg_disk_hours, 0) if avg_disk_hours else None,
        total_network_errors=network_stats[0] or 0,
        total_network_drops=network_stats[1] or 0,
    )


@router.get("/device-summaries", response_model=list[DeviceMetricsSummary])
async def get_device_summaries(
    hours: int = Query(24, ge=1, le=720),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a summary of metrics for each device.

    Useful for displaying a table of all devices with their key metrics.
    """
    now = datetime.utcnow()
    start_time = now - timedelta(hours=hours)

    # Get all active devices
    devices_result = await db.execute(
        select(Device).where(Device.is_active == True).order_by(Device.last_seen_at.desc())
    )
    devices = devices_result.scalars().all()

    summaries = []
    for device in devices:
        # Get packages for this device
        packages_subq = (
            select(TelemetryPackage.id)
            .where(
                TelemetryPackage.device_id == device.id,
                TelemetryPackage.collected_at >= start_time,
            )
            .subquery()
        )

        # CPU metrics
        cpu_result = await db.execute(
            select(
                func.avg(CpuTelemetry.usage_percent),
                func.max(CpuTelemetry.temperature_celsius),
                func.sum(func.cast(CpuTelemetry.is_throttled, Integer)),
            ).where(CpuTelemetry.package_id.in_(packages_subq))
        )
        cpu_stats = cpu_result.one()

        # Memory metrics
        memory_result = await db.execute(
            select(
                func.avg(MemoryTelemetry.ram_percent_used),
                func.max(MemoryTelemetry.ram_total_bytes),
                func.sum(func.cast(MemoryTelemetry.is_memory_pressure, Integer)),
            ).where(MemoryTelemetry.package_id.in_(packages_subq))
        )
        memory_stats = memory_result.one()

        # Battery metrics
        battery_result = await db.execute(
            select(
                func.avg(BatteryTelemetry.percent),
                func.sum(func.cast(BatteryTelemetry.is_critical, Integer)),
            ).where(BatteryTelemetry.package_id.in_(packages_subq))
        )
        battery_stats = battery_result.one()

        # Disk metrics
        disk_result = await db.execute(
            select(
                func.sum(func.cast(SmartTelemetry.smart_passed == False, Integer)),
                func.max(SmartTelemetry.temperature_celsius),
                func.max(SmartTelemetry.power_on_hours),
            ).where(SmartTelemetry.package_id.in_(packages_subq))
        )
        disk_stats = disk_result.one()

        # Network metrics
        network_result = await db.execute(
            select(
                func.sum(NetworkTelemetry.errors_in + NetworkTelemetry.errors_out),
                func.sum(NetworkTelemetry.drops_in + NetworkTelemetry.drops_out),
            ).where(NetworkTelemetry.package_id.in_(packages_subq))
        )
        network_stats = network_result.one()

        summaries.append(DeviceMetricsSummary(
            device_id=device.device_id,
            device_name=device.device_name,
            last_seen_at=device.last_seen_at,
            cpu_usage_avg=round(cpu_stats[0], 2) if cpu_stats[0] else None,
            cpu_temperature_max=cpu_stats[1],
            cpu_throttle_count=cpu_stats[2] or 0,
            ram_usage_avg=round(memory_stats[0], 2) if memory_stats[0] else None,
            ram_total_gb=round(memory_stats[1] / (1024**3), 2) if memory_stats[1] else None,
            memory_pressure_count=memory_stats[2] or 0,
            battery_avg_percent=round(battery_stats[0], 2) if battery_stats[0] else None,
            battery_has_issues=(battery_stats[1] or 0) > 0,
            disk_health_issues=disk_stats[0] or 0,
            disk_temperature_max=disk_stats[1],
            disk_power_on_hours_max=disk_stats[2],
            network_errors_total=network_stats[0] or 0,
            network_drops_total=network_stats[1] or 0,
            needs_replacement=device.needs_replacement,
            replacement_score=device.replacement_score,
        ))

    return summaries


# Need to import Integer for casting booleans
from sqlalchemy import Integer
