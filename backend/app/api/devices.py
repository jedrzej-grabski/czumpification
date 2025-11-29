from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import Optional

from app.database import get_db
from app.models import Device
from app.schemas import DeviceCreate, DeviceResponse, DeviceListResponse, DeviceWithClassification

router = APIRouter()


@router.post("/", response_model=DeviceResponse, status_code=201)
async def create_or_update_device(
    device_data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new device or update an existing one.

    If the device_id already exists, the device info is updated.
    """
    # Check if device exists
    result = await db.execute(
        select(Device).where(Device.device_id == device_data.device_id)
    )
    device = result.scalar_one_or_none()

    if device:
        # Update existing device
        for field, value in device_data.model_dump(exclude_unset=True).items():
            setattr(device, field, value)
        device.is_active = True
    else:
        # Create new device
        device = Device(**device_data.model_dump())
        db.add(device)

    await db.commit()
    await db.refresh(device)

    return device


@router.get("/", response_model=DeviceListResponse)
async def list_devices(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    is_active: Optional[bool] = None,
    platform: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all registered devices with pagination."""
    query = select(Device)

    if is_active is not None:
        query = query.where(Device.is_active == is_active)
    if platform:
        query = query.where(Device.platform == platform)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    # Get page
    query = query.order_by(Device.last_seen_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    devices = result.scalars().all()

    return DeviceListResponse(
        devices=devices,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/with-classification", response_model=list[DeviceWithClassification])
async def list_devices_with_classification(
    needs_replacement: Optional[bool] = None,
    min_replacement_score: Optional[int] = Query(None, ge=0, le=100),
    db: AsyncSession = Depends(get_db),
):
    """
    List all devices with their classification status.

    Returns devices with 0/1 classification result indicating if they should be replaced.
    """
    query = select(Device).where(Device.is_active == True)

    if needs_replacement is not None:
        query = query.where(Device.needs_replacement == needs_replacement)

    if min_replacement_score is not None:
        query = query.where(Device.replacement_score >= min_replacement_score)

    query = query.order_by(Device.replacement_score.desc())

    result = await db.execute(query)
    devices = result.scalars().all()

    return devices


@router.get("/{device_id}", response_model=DeviceWithClassification)
async def get_device(
    device_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific device by ID."""
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    return device


@router.delete("/{device_id}", status_code=204)
async def delete_device(
    device_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a device and all its telemetry data."""
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    await db.delete(device)
    await db.commit()


@router.patch("/{device_id}/deactivate", response_model=DeviceResponse)
async def deactivate_device(
    device_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Mark a device as inactive."""
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    device.is_active = False
    await db.commit()
    await db.refresh(device)

    return device
