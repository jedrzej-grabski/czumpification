import psutil
from typing import Optional
from datetime import datetime


def collect_battery_info() -> Optional[dict]:
    """
    Collect battery status information.

    Returns None if no battery is present (e.g., desktop computers).
    """
    battery = psutil.sensors_battery()

    if battery is None:
        return None

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "percent": battery.percent,
        "power_plugged": battery.power_plugged,
        "seconds_left": battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None,
        # Battery health indicators
        "is_charging": battery.power_plugged and battery.percent < 100,
        "is_full": battery.percent >= 100,
        "is_critical": battery.percent <= 10 and not battery.power_plugged,
    }
