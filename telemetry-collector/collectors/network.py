import psutil
from datetime import datetime


def collect_network_info() -> dict:
    """
    Collect network interface information.

    Network issues can indicate aging hardware (failing NICs)
    or compatibility issues with modern network standards.
    """
    net_io = psutil.net_io_counters()
    net_if_addrs = psutil.net_if_addrs()
    net_if_stats = psutil.net_if_stats()

    interfaces = []
    for name, addrs in net_if_addrs.items():
        stats = net_if_stats.get(name)
        interface_info = {
            "name": name,
            "is_up": stats.isup if stats else False,
            "speed_mbps": stats.speed if stats else None,
            "mtu": stats.mtu if stats else None,
            "addresses": [],
        }

        for addr in addrs:
            interface_info["addresses"].append({
                "family": str(addr.family.name) if hasattr(addr.family, 'name') else str(addr.family),
                "address": addr.address,
                "netmask": addr.netmask,
                "broadcast": addr.broadcast,
            })

        interfaces.append(interface_info)

    return {
        "timestamp": datetime.utcnow().isoformat(),
        # Global network I/O
        "bytes_sent": net_io.bytes_sent,
        "bytes_recv": net_io.bytes_recv,
        "packets_sent": net_io.packets_sent,
        "packets_recv": net_io.packets_recv,
        "errors_in": net_io.errin,
        "errors_out": net_io.errout,
        "drops_in": net_io.dropin,
        "drops_out": net_io.dropout,
        # Interface details
        "interfaces": interfaces,
        # Health indicators
        "has_errors": net_io.errin > 0 or net_io.errout > 0,
        "has_drops": net_io.dropin > 0 or net_io.dropout > 0,
    }
