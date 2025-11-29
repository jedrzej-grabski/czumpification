#!/usr/bin/env python3
"""
Czumpification Telemetry Collector

Collects system telemetry and sends it to the central server for analysis.
Run this on each machine you want to monitor.
"""
import argparse
import logging
import signal
import sys
import time
from datetime import datetime

import schedule

from collector import collect_telemetry, collect_specific
from sender import TelemetrySender
from config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)

# Global flag for graceful shutdown
running = True


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    global running
    logger.info("Received shutdown signal, stopping...")
    running = False


def run_collection(sender: TelemetrySender) -> bool:
    """Run a single telemetry collection and send cycle."""
    try:
        telemetry = collect_telemetry()
        return sender.send_telemetry(telemetry)
    except Exception as e:
        logger.error(f"Error during collection/send cycle: {e}")
        return False


def daemon_mode(sender: TelemetrySender, interval: int):
    """Run the collector as a daemon, collecting at regular intervals."""
    logger.info(f"Starting daemon mode, collecting every {interval} seconds")

    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Schedule the collection job
    schedule.every(interval).seconds.do(run_collection, sender=sender)

    # Run immediately on start
    run_collection(sender)

    # Main loop
    while running:
        schedule.run_pending()
        time.sleep(1)

    logger.info("Daemon stopped")


def main():
    parser = argparse.ArgumentParser(
        description="Czumpification Telemetry Collector",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run once and print telemetry (no sending)
  python main.py --once --dry-run

  # Run as daemon, collecting every 5 minutes
  python main.py --daemon --interval 300

  # Run once and send to server
  python main.py --once

  # Collect only specific telemetry types
  python main.py --once --types cpu memory smart
        """,
    )

    parser.add_argument(
        "--daemon", "-d",
        action="store_true",
        help="Run as daemon (continuous collection)",
    )
    parser.add_argument(
        "--once", "-1",
        action="store_true",
        help="Run once and exit",
    )
    parser.add_argument(
        "--interval", "-i",
        type=int,
        default=settings.collection_interval,
        help=f"Collection interval in seconds (default: {settings.collection_interval})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Collect telemetry but don't send to server (prints to stdout)",
    )
    parser.add_argument(
        "--types", "-t",
        nargs="+",
        choices=["system", "cpu", "memory", "battery", "smart", "network"],
        help="Collect only specific telemetry types",
    )
    parser.add_argument(
        "--backend-url",
        type=str,
        default=settings.backend_url,
        help=f"Backend server URL (default: {settings.backend_url})",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    if not args.daemon and not args.once:
        parser.print_help()
        sys.exit(1)

    logger.info(f"Device ID: {settings.device_id}")
    logger.info(f"Device Name: {settings.device_name}")
    logger.info(f"Backend URL: {args.backend_url}")

    if args.dry_run:
        # Dry run mode - just collect and print
        import json
        if args.types:
            telemetry = collect_specific(*args.types)
        else:
            telemetry = collect_telemetry()
        print(json.dumps(telemetry, indent=2, default=str))
        sys.exit(0)

    # Initialize sender
    sender = TelemetrySender(backend_url=args.backend_url)

    # Check connection
    if not sender.check_connection():
        logger.warning("Cannot connect to backend server, will retry...")

    try:
        if args.once:
            # Single collection
            if args.types:
                telemetry = collect_specific(*args.types)
            else:
                telemetry = collect_telemetry()
            success = sender.send_telemetry(telemetry)
            sys.exit(0 if success else 1)
        else:
            # Daemon mode
            daemon_mode(sender, args.interval)

    finally:
        sender.close()


if __name__ == "__main__":
    main()
