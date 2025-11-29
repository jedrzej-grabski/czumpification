from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime
from typing import Optional

from app.database import get_db
from app.models import Device, ClassificationResult, ClassificationConfig
from app.schemas import (
    ClassificationResultResponse,
    ClassificationConfigSchema,
    ClassificationConfigUpdate,
    FleetStatusResponse,
)
from app.services.classifier import classify_device, run_fleet_classification

router = APIRouter()


@router.get("/config", response_model=ClassificationConfigSchema)
async def get_classification_config(db: AsyncSession = Depends(get_db)):
    """Get the current classification configuration."""
    result = await db.execute(select(ClassificationConfig).limit(1))
    config = result.scalar_one_or_none()

    if not config:
        # Create default config
        config = ClassificationConfig()
        db.add(config)
        await db.commit()
        await db.refresh(config)

    return config


@router.patch("/config", response_model=ClassificationConfigSchema)
async def update_classification_config(
    updates: ClassificationConfigUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update classification configuration."""
    result = await db.execute(select(ClassificationConfig).limit(1))
    config = result.scalar_one_or_none()

    if not config:
        config = ClassificationConfig()
        db.add(config)

    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(config, field, value)

    await db.commit()
    await db.refresh(config)

    return config


@router.get("/fleet-status", response_model=FleetStatusResponse)
async def get_fleet_status(db: AsyncSession = Depends(get_db)):
    """
    Get the current fleet classification status.

    Shows how many devices need replacement and if the threshold is exceeded.
    """
    # Get config
    result = await db.execute(select(ClassificationConfig).limit(1))
    config = result.scalar_one_or_none()
    threshold = config.replacement_threshold_percent if config else 30.0

    # Count devices
    total_result = await db.execute(select(func.count(Device.id)))
    total_devices = total_result.scalar()

    active_result = await db.execute(
        select(func.count(Device.id)).where(Device.is_active == True)
    )
    active_devices = active_result.scalar()

    replacement_result = await db.execute(
        select(func.count(Device.id)).where(
            Device.is_active == True,
            Device.needs_replacement == True,
        )
    )
    devices_needing_replacement = replacement_result.scalar()

    replacement_percentage = (
        (devices_needing_replacement / active_devices * 100)
        if active_devices > 0 else 0.0
    )

    # Get last classification time
    last_result = await db.execute(
        select(ClassificationResult.classified_at)
        .order_by(ClassificationResult.classified_at.desc())
        .limit(1)
    )
    last_classification = last_result.scalar_one_or_none()

    return FleetStatusResponse(
        total_devices=total_devices,
        active_devices=active_devices,
        devices_needing_replacement=devices_needing_replacement,
        replacement_percentage=round(replacement_percentage, 2),
        threshold_percentage=threshold,
        threshold_exceeded=replacement_percentage >= threshold,
        last_classification_run=last_classification,
    )


@router.post("/run")
async def run_classification(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger classification for all active devices.

    This runs in the background and updates device classification status.
    """
    # Count active devices
    result = await db.execute(
        select(func.count(Device.id)).where(Device.is_active == True)
    )
    active_count = result.scalar()

    # Queue background task
    background_tasks.add_task(run_fleet_classification)

    return {
        "status": "classification_started",
        "devices_to_classify": active_count,
        "message": "Classification is running in the background",
    }


@router.post("/device/{device_id}")
async def classify_single_device(
    device_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Run classification for a single device."""
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    classification_result = await classify_device(device.id, db)

    return {
        "device_id": device_id,
        "needs_replacement": classification_result.needs_replacement,
        "replacement_score": classification_result.replacement_score,
        "confidence_score": classification_result.confidence_score,
        "factors": classification_result.factors,
    }


@router.get("/device/{device_id}/history", response_model=list[ClassificationResultResponse])
async def get_device_classification_history(
    device_id: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    """Get classification history for a device."""
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    result = await db.execute(
        select(ClassificationResult)
        .where(ClassificationResult.device_id == device.id)
        .order_by(ClassificationResult.classified_at.desc())
        .limit(limit)
    )
    history = result.scalars().all()

    return history
