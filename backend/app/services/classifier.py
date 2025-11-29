"""
Device Replacement Classifier

This module contains the classification logic for determining whether a device
needs to be replaced. The classifier analyzes telemetry data and produces a
replacement score and decision.

TODO: This is a placeholder implementation. The actual classification logic
should be implemented based on your specific requirements. Consider:
- Using machine learning models (scikit-learn, etc.)
- Implementing rule-based classification
- Training on historical data of actual replacements
"""
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy import select, func

from app.database import async_session, engine
from app.models import (
    Device,
    TelemetryPackage,
    CpuTelemetry,
    MemoryTelemetry,
    BatteryTelemetry,
    SmartTelemetry,
    NetworkTelemetry,
    ClassificationResult,
    ClassificationConfig,
)

logger = logging.getLogger(__name__)

CLASSIFIER_VERSION = "0.1.0-placeholder"


async def get_config(db: AsyncSession) -> ClassificationConfig:
    """Get or create classification configuration."""
    result = await db.execute(select(ClassificationConfig).limit(1))
    config = result.scalar_one_or_none()

    if not config:
        config = ClassificationConfig()
        db.add(config)
        await db.commit()
        await db.refresh(config)

    return config


async def classify_device(device_db_id: str, db: AsyncSession) -> ClassificationResult:
    """
    Classify a single device based on its telemetry history.

    This is a placeholder implementation that uses simple rules.
    Replace with ML-based classification for production use.

    Args:
        device_db_id: The database ID (UUID) of the device
        db: Database session

    Returns:
        ClassificationResult with the classification decision
    """
    config = await get_config(db)

    # Get device
    result = await db.execute(select(Device).where(Device.id == device_db_id))
    device = result.scalar_one_or_none()

    if not device:
        raise ValueError(f"Device not found: {device_db_id}")

    # Analysis time window (last 30 days)
    analysis_start = datetime.utcnow() - timedelta(days=30)

    # Get telemetry packages
    packages_subq = (
        select(TelemetryPackage.id)
        .where(
            TelemetryPackage.device_id == device_db_id,
            TelemetryPackage.collected_at >= analysis_start,
        )
        .subquery()
    )

    # Initialize factors dict
    factors = {}
    total_score = 0.0
    total_weight = 0.0

    # ===== BATTERY HEALTH ANALYSIS =====
    battery_result = await db.execute(
        select(
            func.avg(BatteryTelemetry.percent),
            func.sum(func.cast(BatteryTelemetry.is_critical, type_=Integer)),
            func.count(BatteryTelemetry.id),
        ).where(BatteryTelemetry.package_id.in_(packages_subq))
    )
    battery_stats = battery_result.one()

    if battery_stats[2] and battery_stats[2] > 0:
        avg_battery = battery_stats[0] or 100
        critical_count = battery_stats[1] or 0

        # Score: lower average battery = higher score
        battery_score = max(0, (config.battery_critical_percent - avg_battery) / config.battery_critical_percent * 100)

        # Add penalty for critical events
        battery_score += min(50, critical_count * 5)

        battery_score = min(100, battery_score)
        factors["battery_health"] = {
            "score": round(battery_score, 2),
            "avg_percent": round(avg_battery, 2),
            "critical_events": critical_count,
        }
        total_score += battery_score * config.weight_battery_health
        total_weight += config.weight_battery_health

    # ===== DISK HEALTH ANALYSIS =====
    disk_result = await db.execute(
        select(
            func.sum(func.cast(SmartTelemetry.smart_passed == False, type_=Integer)),
            func.max(SmartTelemetry.power_on_hours),
            func.count(SmartTelemetry.id),
        ).where(SmartTelemetry.package_id.in_(packages_subq))
    )
    disk_stats = disk_result.one()

    if disk_stats[2] and disk_stats[2] > 0:
        smart_failures = disk_stats[0] or 0
        max_power_hours = disk_stats[1] or 0

        # Score based on SMART failures
        disk_score = min(100, smart_failures * 30)  # Each failure adds 30 points

        # Score based on power-on hours
        if max_power_hours > config.disk_power_on_hours_warning:
            hours_factor = (max_power_hours - config.disk_power_on_hours_warning) / config.disk_power_on_hours_warning
            disk_score += min(50, hours_factor * 50)

        disk_score = min(100, disk_score)
        factors["disk_health"] = {
            "score": round(disk_score, 2),
            "smart_failures": smart_failures,
            "max_power_on_hours": max_power_hours,
        }
        total_score += disk_score * config.weight_disk_health
        total_weight += config.weight_disk_health

    # ===== CPU PERFORMANCE ANALYSIS =====
    cpu_result = await db.execute(
        select(
            func.avg(CpuTelemetry.usage_percent),
            func.sum(func.cast(CpuTelemetry.is_throttled, type_=Integer)),
            func.sum(func.cast(CpuTelemetry.is_overheating, type_=Integer)),
            func.count(CpuTelemetry.id),
        ).where(CpuTelemetry.package_id.in_(packages_subq))
    )
    cpu_stats = cpu_result.one()

    if cpu_stats[3] and cpu_stats[3] > 0:
        sample_count = cpu_stats[3]
        throttle_count = cpu_stats[1] or 0
        overheat_count = cpu_stats[2] or 0

        throttle_percent = (throttle_count / sample_count) * 100
        overheat_percent = (overheat_count / sample_count) * 100

        # Score based on throttling frequency
        cpu_score = 0
        if throttle_percent > config.cpu_throttle_frequency_percent:
            cpu_score += (throttle_percent - config.cpu_throttle_frequency_percent)

        # Heavy penalty for overheating
        cpu_score += overheat_percent * 2

        cpu_score = min(100, cpu_score)
        factors["cpu_performance"] = {
            "score": round(cpu_score, 2),
            "throttle_percent": round(throttle_percent, 2),
            "overheat_percent": round(overheat_percent, 2),
        }
        total_score += cpu_score * config.weight_cpu_performance
        total_weight += config.weight_cpu_performance

    # ===== MEMORY PRESSURE ANALYSIS =====
    memory_result = await db.execute(
        select(
            func.sum(func.cast(MemoryTelemetry.is_memory_pressure, type_=Integer)),
            func.sum(func.cast(MemoryTelemetry.is_swap_heavy, type_=Integer)),
            func.count(MemoryTelemetry.id),
        ).where(MemoryTelemetry.package_id.in_(packages_subq))
    )
    memory_stats = memory_result.one()

    if memory_stats[2] and memory_stats[2] > 0:
        sample_count = memory_stats[2]
        pressure_count = memory_stats[0] or 0
        swap_heavy_count = memory_stats[1] or 0

        pressure_percent = (pressure_count / sample_count) * 100
        swap_percent = (swap_heavy_count / sample_count) * 100

        # Score based on memory pressure frequency
        memory_score = 0
        if pressure_percent > config.memory_pressure_frequency_percent:
            memory_score += (pressure_percent - config.memory_pressure_frequency_percent)

        # Add penalty for heavy swap usage
        memory_score += swap_percent * 0.5

        memory_score = min(100, memory_score)
        factors["memory_pressure"] = {
            "score": round(memory_score, 2),
            "pressure_percent": round(pressure_percent, 2),
            "swap_heavy_percent": round(swap_percent, 2),
        }
        total_score += memory_score * config.weight_memory_pressure
        total_weight += config.weight_memory_pressure

    # ===== DEVICE AGE ANALYSIS =====
    if device.first_seen_at:
        device_age_days = (datetime.utcnow() - device.first_seen_at).days

        # Score increases with age (assuming devices > 5 years are aging)
        age_threshold_days = 5 * 365  # 5 years
        if device_age_days > age_threshold_days:
            age_score = min(100, (device_age_days - age_threshold_days) / 365 * 20)
        else:
            age_score = 0

        factors["device_age"] = {
            "score": round(age_score, 2),
            "age_days": device_age_days,
            "age_years": round(device_age_days / 365, 1),
        }
        total_score += age_score * config.weight_device_age
        total_weight += config.weight_device_age

    # Calculate final replacement score (0-100)
    if total_weight > 0:
        replacement_score = int(total_score / total_weight)
    else:
        replacement_score = 0

    # Determine if replacement is needed (score >= 50)
    # TODO: This threshold should be configurable
    needs_replacement = replacement_score >= 50

    # Confidence score based on amount of data
    # More samples = higher confidence
    total_samples = sum([
        battery_stats[2] or 0,
        disk_stats[2] or 0,
        cpu_stats[3] or 0,
        memory_stats[2] or 0,
    ])
    confidence = min(1.0, total_samples / 100)  # 100 samples for full confidence

    # Create classification result
    classification = ClassificationResult(
        device_id=device_db_id,
        needs_replacement=needs_replacement,
        confidence_score=round(confidence, 3),
        replacement_score=replacement_score,
        factors=factors,
        classifier_version=CLASSIFIER_VERSION,
    )

    db.add(classification)

    # Update device with latest classification
    device.needs_replacement = needs_replacement
    device.replacement_score = replacement_score
    device.last_classified_at = datetime.utcnow()

    await db.commit()
    await db.refresh(classification)

    logger.info(
        f"Classified device {device.device_id}: "
        f"score={replacement_score}, needs_replacement={needs_replacement}"
    )

    return classification


async def run_fleet_classification():
    """
    Run classification for all active devices.

    This is designed to run as a background task.
    """
    logger.info("Starting fleet classification...")

    async with async_session() as db:
        # Get all active devices
        result = await db.execute(
            select(Device).where(Device.is_active == True)
        )
        devices = result.scalars().all()

        classified_count = 0
        error_count = 0

        for device in devices:
            try:
                await classify_device(device.id, db)
                classified_count += 1
            except Exception as e:
                logger.error(f"Failed to classify device {device.device_id}: {e}")
                error_count += 1

        logger.info(
            f"Fleet classification complete: "
            f"{classified_count} classified, {error_count} errors"
        )

        # Check if threshold is exceeded and send notification
        await check_threshold_notification(db)


async def check_threshold_notification(db: AsyncSession):
    """
    Check if replacement threshold is exceeded and send notification.

    TODO: Implement actual notification sending (email, webhook, etc.)
    """
    config = await get_config(db)

    if not config.notification_enabled:
        return

    # Count devices needing replacement
    total_result = await db.execute(
        select(func.count(Device.id)).where(Device.is_active == True)
    )
    total_active = total_result.scalar() or 0

    replacement_result = await db.execute(
        select(func.count(Device.id)).where(
            Device.is_active == True,
            Device.needs_replacement == True,
        )
    )
    needs_replacement = replacement_result.scalar() or 0

    if total_active == 0:
        return

    replacement_percent = (needs_replacement / total_active) * 100

    if replacement_percent >= config.replacement_threshold_percent:
        logger.warning(
            f"THRESHOLD EXCEEDED: {replacement_percent:.1f}% of devices "
            f"({needs_replacement}/{total_active}) need replacement "
            f"(threshold: {config.replacement_threshold_percent}%)"
        )

        # TODO: Implement actual notification
        # - Send email to config.notification_email
        # - POST to config.notification_webhook_url
        # For now, just log it


# Import for casting
from sqlalchemy import Integer
