import platform
import psutil
from datetime import datetime
from typing import Optional


def collect_system_info() -> dict:
    """
    Collect general system information.

    This provides context about the device being monitored.
    """
    boot_time = psutil.boot_time()
    uptime_seconds = (datetime.now().timestamp() - boot_time)

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "hostname": platform.node(),
        "platform": platform.system(),
        "platform_version": platform.version(),
        "platform_release": platform.release(),
        "architecture": platform.machine(),
        "processor": platform.processor() or _get_cpu_model(),
        "python_version": platform.python_version(),
        "boot_time": datetime.fromtimestamp(boot_time).isoformat(),
        "uptime_seconds": int(uptime_seconds),
        "uptime_days": round(uptime_seconds / 86400, 2),
        "users_logged_in": len(psutil.users()),
    }


def _get_cpu_model() -> Optional[str]:
    """Get CPU model name from /proc/cpuinfo on Linux."""
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":")[1].strip()
    except (FileNotFoundError, PermissionError):
        pass
    return None
