from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from typing import Optional

from app.database import get_db
from app.models import (
    Device,
    TelemetryPackage,
    SystemTelemetry,
    CpuTelemetry,
    MemoryTelemetry,
    BatteryTelemetry,
    SmartTelemetry,
    NetworkTelemetry,
)
from app.schemas import TelemetryPackageCreate, TelemetryPackageResponse

router = APIRouter()


@router.post("/", response_model=TelemetryPackageResponse, status_code=201)
async def receive_telemetry(
    telemetry_data: TelemetryPackageCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Receive and store telemetry data from a device.

    This endpoint is called by telemetry collectors running on monitored machines.
    """
    # Get or create device
    result = await db.execute(
        select(Device).where(Device.device_id == telemetry_data.device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        # Auto-register the device
        device = Device(
            device_id=telemetry_data.device_id,
            device_name=telemetry_data.device_name,
        )
        db.add(device)
        await db.flush()

    # Update device metadata from system telemetry if available
    if telemetry_data.system:
        device.hostname = telemetry_data.system.hostname
        device.platform = telemetry_data.system.platform
        device.platform_version = telemetry_data.system.platform_version
        device.architecture = telemetry_data.system.architecture
        device.processor = telemetry_data.system.processor

    device.last_seen_at = datetime.utcnow()
    device.is_active = True

    # Create telemetry package
    package = TelemetryPackage(
        device_id=device.id,
        collected_at=telemetry_data.collected_at,
    )
    db.add(package)
    await db.flush()

    # Store system telemetry
    if telemetry_data.system:
        system = SystemTelemetry(
            package_id=package.id,
            **telemetry_data.system.model_dump(exclude={"timestamp"}),
        )
        db.add(system)

    # Store CPU telemetry
    if telemetry_data.cpu:
        cpu_data = telemetry_data.cpu.model_dump(exclude={"timestamp", "load_average"})
        if telemetry_data.cpu.load_average:
            cpu_data["load_average_1min"] = telemetry_data.cpu.load_average.min_1
            cpu_data["load_average_5min"] = telemetry_data.cpu.load_average.min_5
            cpu_data["load_average_15min"] = telemetry_data.cpu.load_average.min_15
        cpu = CpuTelemetry(package_id=package.id, **cpu_data)
        db.add(cpu)

    # Store memory telemetry
    if telemetry_data.memory:
        memory = MemoryTelemetry(
            package_id=package.id,
            **telemetry_data.memory.model_dump(exclude={"timestamp"}),
        )
        db.add(memory)

    # Store battery telemetry
    if telemetry_data.battery:
        battery = BatteryTelemetry(
            package_id=package.id,
            **telemetry_data.battery.model_dump(exclude={"timestamp"}),
        )
        db.add(battery)

    # Store SMART telemetry for each disk
    if telemetry_data.smart:
        for disk in telemetry_data.smart:
            smart = SmartTelemetry(
                package_id=package.id,
                **disk.model_dump(exclude={"timestamp"}),
            )
            db.add(smart)

    # Store network telemetry
    if telemetry_data.network:
        network = NetworkTelemetry(
            package_id=package.id,
            **telemetry_data.network.model_dump(exclude={"timestamp"}),
        )
        db.add(network)

    await db.commit()
    await db.refresh(package)

    return TelemetryPackageResponse(
        id=package.id,
        device_id=telemetry_data.device_id,
        collected_at=package.collected_at,
        received_at=package.received_at,
    )


@router.get("/device/{device_id}", response_model=list[TelemetryPackageResponse])
async def get_device_telemetry(
    device_id: str,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """Get telemetry packages for a specific device."""
    # Get device
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    # Build query
    query = select(TelemetryPackage).where(TelemetryPackage.device_id == device.id)

    if start_time:
        query = query.where(TelemetryPackage.collected_at >= start_time)
    if end_time:
        query = query.where(TelemetryPackage.collected_at <= end_time)

    query = query.order_by(TelemetryPackage.collected_at.desc()).limit(limit)

    result = await db.execute(query)
    packages = result.scalars().all()

    return [
        TelemetryPackageResponse(
            id=p.id,
            device_id=device_id,
            collected_at=p.collected_at,
            received_at=p.received_at,
        )
        for p in packages
    ]


@router.get("/device/{device_id}/latest")
async def get_latest_telemetry(
    device_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get the latest telemetry data for a device."""
    # Get device
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    # Get latest package
    result = await db.execute(
        select(TelemetryPackage)
        .where(TelemetryPackage.device_id == device.id)
        .order_by(TelemetryPackage.collected_at.desc())
        .limit(1)
    )
    package = result.scalar_one_or_none()

    if not package:
        raise HTTPException(status_code=404, detail="No telemetry data found")

    # Load related telemetry data
    response = {
        "package_id": package.id,
        "device_id": device_id,
        "collected_at": package.collected_at,
        "received_at": package.received_at,
    }

    # Load system telemetry
    result = await db.execute(
        select(SystemTelemetry).where(SystemTelemetry.package_id == package.id)
    )
    system = result.scalar_one_or_none()
    if system:
        response["system"] = {
            "hostname": system.hostname,
            "platform": system.platform,
            "platform_version": system.platform_version,
            "architecture": system.architecture,
            "processor": system.processor,
            "uptime_days": system.uptime_days,
            "users_logged_in": system.users_logged_in,
        }

    # Load CPU telemetry
    result = await db.execute(
        select(CpuTelemetry).where(CpuTelemetry.package_id == package.id)
    )
    cpu = result.scalar_one_or_none()
    if cpu:
        response["cpu"] = {
            "physical_cores": cpu.physical_cores,
            "logical_cores": cpu.logical_cores,
            "usage_percent": cpu.usage_percent,
            "temperature_celsius": cpu.temperature_celsius,
            "is_throttled": cpu.is_throttled,
            "is_high_load": cpu.is_high_load,
            "is_overheating": cpu.is_overheating,
        }

    # Load memory telemetry
    result = await db.execute(
        select(MemoryTelemetry).where(MemoryTelemetry.package_id == package.id)
    )
    memory = result.scalar_one_or_none()
    if memory:
        response["memory"] = {
            "ram_total_gb": memory.ram_total_bytes / (1024**3) if memory.ram_total_bytes else None,
            "ram_percent_used": memory.ram_percent_used,
            "swap_percent_used": memory.swap_percent_used,
            "is_memory_pressure": memory.is_memory_pressure,
            "is_swap_heavy": memory.is_swap_heavy,
        }

    # Load battery telemetry
    result = await db.execute(
        select(BatteryTelemetry).where(BatteryTelemetry.package_id == package.id)
    )
    battery = result.scalar_one_or_none()
    if battery:
        response["battery"] = {
            "percent": battery.percent,
            "power_plugged": battery.power_plugged,
            "is_critical": battery.is_critical,
        }

    # Load SMART telemetry
    result = await db.execute(
        select(SmartTelemetry).where(SmartTelemetry.package_id == package.id)
    )
    smart_data = result.scalars().all()
    if smart_data:
        response["disks"] = [
            {
                "device": s.device,
                "model": s.model,
                "smart_passed": s.smart_passed,
                "temperature_celsius": s.temperature_celsius,
                "power_on_hours": s.power_on_hours,
                "is_ssd": s.is_ssd,
                "is_nvme": s.is_nvme,
            }
            for s in smart_data
        ]

    # Load network telemetry
    result = await db.execute(
        select(NetworkTelemetry).where(NetworkTelemetry.package_id == package.id)
    )
    network = result.scalar_one_or_none()
    if network:
        response["network"] = {
            "bytes_sent": network.bytes_sent,
            "bytes_recv": network.bytes_recv,
            "errors_in": network.errors_in,
            "errors_out": network.errors_out,
            "has_errors": network.has_errors,
            "has_drops": network.has_drops,
        }

    return response
