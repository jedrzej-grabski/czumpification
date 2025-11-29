from fastapi import APIRouter

from app.api import devices, telemetry, classification, aggregation, health

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(devices.router, prefix="/devices", tags=["devices"])
api_router.include_router(telemetry.router, prefix="/telemetry", tags=["telemetry"])
api_router.include_router(classification.router, prefix="/classification", tags=["classification"])
api_router.include_router(aggregation.router, prefix="/aggregation", tags=["aggregation"])
