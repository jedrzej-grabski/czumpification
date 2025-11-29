import psutil
from datetime import datetime
from typing import Optional


def collect_cpu_info() -> dict:
    """
    Collect CPU information and current usage statistics.

    Consistent high CPU usage or thermal throttling can indicate
    hardware that's struggling with modern workloads.
    """
    cpu_freq = psutil.cpu_freq()
    cpu_times = psutil.cpu_times_percent(interval=1)

    # Try to get CPU temperature
    temperature = _get_cpu_temperature()

    return {
        "timestamp": datetime.utcnow().isoformat(),
        # CPU specs
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "frequency_current_mhz": cpu_freq.current if cpu_freq else None,
        "frequency_min_mhz": cpu_freq.min if cpu_freq else None,
        "frequency_max_mhz": cpu_freq.max if cpu_freq else None,
        # CPU usage
        "usage_percent": psutil.cpu_percent(interval=None),
        "usage_per_core": psutil.cpu_percent(percpu=True),
        # CPU time breakdown
        "user_percent": cpu_times.user,
        "system_percent": cpu_times.system,
        "idle_percent": cpu_times.idle,
        "iowait_percent": getattr(cpu_times, 'iowait', None),
        # Thermal
        "temperature_celsius": temperature,
        # Load average (1, 5, 15 min)
        "load_average": _get_load_average(),
        # Health indicators
        "is_throttled": _is_cpu_throttled(cpu_freq),
        "is_high_load": psutil.cpu_percent() > 90,
        "is_overheating": temperature > 85 if temperature else False,
    }


def _get_cpu_temperature() -> Optional[float]:
    """Get CPU temperature from available sensors."""
    try:
        temps = psutil.sensors_temperatures()
        if not temps:
            return None

        # Try common sensor names
        for name in ['coretemp', 'k10temp', 'cpu_thermal', 'acpitz']:
            if name in temps:
                # Return the highest core temperature
                return max(t.current for t in temps[name])

        # Return first available temperature
        for sensor_temps in temps.values():
            if sensor_temps:
                return sensor_temps[0].current

    except (AttributeError, KeyError):
        pass

    return None


def _get_load_average() -> Optional[tuple[float, float, float]]:
    """Get system load average (Unix only)."""
    try:
        load = psutil.getloadavg()
        return {
            "1min": round(load[0], 2),
            "5min": round(load[1], 2),
            "15min": round(load[2], 2),
        }
    except (AttributeError, OSError):
        return None


def _is_cpu_throttled(cpu_freq) -> bool:
    """Check if CPU appears to be thermally throttled."""
    if not cpu_freq or not cpu_freq.max:
        return False

    # If current frequency is significantly below max, might be throttled
    return cpu_freq.current < (cpu_freq.max * 0.7)
