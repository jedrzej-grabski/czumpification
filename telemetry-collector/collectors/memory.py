import psutil
from datetime import datetime


def collect_memory_info() -> dict:
    """
    Collect RAM and swap memory information.

    High swap usage or memory pressure can indicate aging hardware
    struggling to keep up with modern workloads.
    """
    virtual = psutil.virtual_memory()
    swap = psutil.swap_memory()

    return {
        "timestamp": datetime.utcnow().isoformat(),
        # RAM
        "ram_total_bytes": virtual.total,
        "ram_available_bytes": virtual.available,
        "ram_used_bytes": virtual.used,
        "ram_percent_used": virtual.percent,
        "ram_cached_bytes": getattr(virtual, 'cached', None),
        "ram_buffers_bytes": getattr(virtual, 'buffers', None),
        # Swap
        "swap_total_bytes": swap.total,
        "swap_used_bytes": swap.used,
        "swap_free_bytes": swap.free,
        "swap_percent_used": swap.percent,
        "swap_sin_bytes": swap.sin,  # bytes swapped in from disk
        "swap_sout_bytes": swap.sout,  # bytes swapped out to disk
        # Health indicators
        "is_memory_pressure": virtual.percent > 90,
        "is_swap_heavy": swap.percent > 50 if swap.total > 0 else False,
    }
