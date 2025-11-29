import subprocess
import json
import shutil
from typing import Optional
from datetime import datetime


def collect_smart_info() -> Optional[list[dict]]:
    """
    Collect SMART data from all drives.

    Uses smartctl command-line tool for reliability.
    Requires smartmontools to be installed and appropriate permissions.
    """
    smartctl_path = shutil.which("smartctl")
    if not smartctl_path:
        return _collect_smart_fallback()

    drives = _discover_drives()
    if not drives:
        return None

    smart_data = []
    for drive in drives:
        try:
            result = subprocess.run(
                ["smartctl", "-j", "-a", drive],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode in [0, 4]:  # 0 = OK, 4 = some attributes failing
                data = json.loads(result.stdout)
                smart_data.append(_parse_smartctl_output(drive, data))
        except (subprocess.TimeoutExpired, json.JSONDecodeError, PermissionError):
            continue

    return smart_data if smart_data else None


def _discover_drives() -> list[str]:
    """Discover available drives using smartctl --scan."""
    try:
        result = subprocess.run(
            ["smartctl", "--scan", "-j"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return [device["name"] for device in data.get("devices", [])]
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
        pass

    # Fallback: common drive paths
    import os
    common_paths = ["/dev/sda", "/dev/sdb", "/dev/nvme0n1", "/dev/nvme1n1"]
    return [p for p in common_paths if os.path.exists(p)]


def _parse_smartctl_output(drive: str, data: dict) -> dict:
    """Parse smartctl JSON output into our schema."""
    smart_status = data.get("smart_status", {})
    ata_smart = data.get("ata_smart_attributes", {}).get("table", [])

    # Extract key health indicators
    health_indicators = {}
    critical_attributes = {
        5: "reallocated_sector_count",
        187: "reported_uncorrectable_errors",
        188: "command_timeout",
        197: "current_pending_sector_count",
        198: "offline_uncorrectable",
        199: "udma_crc_error_count",
    }

    for attr in ata_smart:
        attr_id = attr.get("id")
        if attr_id in critical_attributes:
            health_indicators[critical_attributes[attr_id]] = {
                "value": attr.get("value"),
                "worst": attr.get("worst"),
                "threshold": attr.get("thresh"),
                "raw_value": attr.get("raw", {}).get("value"),
            }

    # NVMe specific attributes
    nvme_smart = data.get("nvme_smart_health_information_log", {})

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "device": drive,
        "model": data.get("model_name", "Unknown"),
        "serial": data.get("serial_number", "Unknown"),
        "firmware": data.get("firmware_version", "Unknown"),
        "capacity_bytes": data.get("user_capacity", {}).get("bytes"),
        "smart_passed": smart_status.get("passed", None),
        "temperature_celsius": data.get("temperature", {}).get("current"),
        "power_on_hours": data.get("power_on_time", {}).get("hours"),
        "power_cycle_count": data.get("power_cycle_count"),
        "health_indicators": health_indicators,
        # NVMe specific
        "nvme_percentage_used": nvme_smart.get("percentage_used"),
        "nvme_available_spare": nvme_smart.get("available_spare"),
        "nvme_available_spare_threshold": nvme_smart.get("available_spare_threshold"),
        "nvme_media_errors": nvme_smart.get("media_errors"),
        "is_ssd": data.get("rotation_rate", 1) == 0,
        "is_nvme": "nvme" in drive.lower(),
    }


def _collect_smart_fallback() -> Optional[list[dict]]:
    """
    Fallback SMART collection when smartctl is not available.

    Uses pySMART library which may have limited functionality.
    """
    try:
        from pySMART import DeviceList
        devices = DeviceList()

        if not devices.devices:
            return None

        smart_data = []
        for device in devices.devices:
            smart_data.append({
                "timestamp": datetime.utcnow().isoformat(),
                "device": device.name,
                "model": device.model or "Unknown",
                "serial": device.serial or "Unknown",
                "firmware": device.firmware or "Unknown",
                "capacity_bytes": None,
                "smart_passed": device.assessment == "PASS",
                "temperature_celsius": device.temperature,
                "power_on_hours": None,
                "power_cycle_count": None,
                "health_indicators": {},
                "is_ssd": device.is_ssd if hasattr(device, 'is_ssd') else None,
                "is_nvme": "nvme" in (device.name or "").lower(),
            })

        return smart_data if smart_data else None
    except Exception:
        return None
