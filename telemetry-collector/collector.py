import logging
from datetime import datetime
from typing import Optional

from collectors import (
    collect_battery_info,
    collect_smart_info,
    collect_system_info,
    collect_memory_info,
    collect_cpu_info,
    collect_network_info,
)
from config import settings

logger = logging.getLogger(__name__)


def collect_telemetry() -> dict:
    """
    Collect all telemetry data from the current machine.

    Returns a complete telemetry package ready to be sent to the server.
    """
    logger.info("Starting telemetry collection...")

    package = {
        "device_id": settings.device_id,
        "device_name": settings.device_name,
        "collected_at": datetime.utcnow().isoformat(),
    }

    # Collect each type of telemetry
    collectors = {
        "system": collect_system_info,
        "cpu": collect_cpu_info,
        "memory": collect_memory_info,
        "battery": collect_battery_info,
        "smart": collect_smart_info,
        "network": collect_network_info,
    }

    for name, collector in collectors.items():
        try:
            logger.debug(f"Collecting {name} telemetry...")
            package[name] = collector()
            logger.debug(f"Successfully collected {name} telemetry")
        except Exception as e:
            logger.warning(f"Failed to collect {name} telemetry: {e}")
            package[name] = None

    logger.info("Telemetry collection complete")
    return package


def collect_specific(*telemetry_types: str) -> dict:
    """
    Collect only specific types of telemetry.

    Args:
        telemetry_types: Names of telemetry to collect
                        (system, cpu, memory, battery, smart, network)
    """
    collectors = {
        "system": collect_system_info,
        "cpu": collect_cpu_info,
        "memory": collect_memory_info,
        "battery": collect_battery_info,
        "smart": collect_smart_info,
        "network": collect_network_info,
    }

    package = {
        "device_id": settings.device_id,
        "device_name": settings.device_name,
        "collected_at": datetime.utcnow().isoformat(),
    }

    for telemetry_type in telemetry_types:
        if telemetry_type in collectors:
            try:
                package[telemetry_type] = collectors[telemetry_type]()
            except Exception as e:
                logger.warning(f"Failed to collect {telemetry_type}: {e}")
                package[telemetry_type] = None
        else:
            logger.warning(f"Unknown telemetry type: {telemetry_type}")

    return package
