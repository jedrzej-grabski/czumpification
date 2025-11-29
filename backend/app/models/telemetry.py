from sqlalchemy import Column, String, DateTime, Float, Integer, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


class TelemetryPackage(Base):
    """A single telemetry collection from a device."""

    __tablename__ = "telemetry_packages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id = Column(String(36), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    collected_at = Column(DateTime(timezone=True), nullable=False, index=True)
    received_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    device = relationship("Device", back_populates="telemetry_packages")
    system = relationship("SystemTelemetry", back_populates="package", uselist=False, cascade="all, delete-orphan")
    cpu = relationship("CpuTelemetry", back_populates="package", uselist=False, cascade="all, delete-orphan")
    memory = relationship("MemoryTelemetry", back_populates="package", uselist=False, cascade="all, delete-orphan")
    battery = relationship("BatteryTelemetry", back_populates="package", uselist=False, cascade="all, delete-orphan")
    smart = relationship("SmartTelemetry", back_populates="package", cascade="all, delete-orphan")
    network = relationship("NetworkTelemetry", back_populates="package", uselist=False, cascade="all, delete-orphan")


class SystemTelemetry(Base):
    """System information telemetry."""

    __tablename__ = "system_telemetry"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    package_id = Column(String(36), ForeignKey("telemetry_packages.id", ondelete="CASCADE"), nullable=False)

    hostname = Column(String(255))
    platform = Column(String(50))
    platform_version = Column(Text)
    platform_release = Column(String(255))
    architecture = Column(String(50))
    processor = Column(Text)
    python_version = Column(String(50))
    boot_time = Column(DateTime(timezone=True))
    uptime_seconds = Column(Integer)
    uptime_days = Column(Float)
    users_logged_in = Column(Integer)

    package = relationship("TelemetryPackage", back_populates="system")


class CpuTelemetry(Base):
    """CPU telemetry data."""

    __tablename__ = "cpu_telemetry"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    package_id = Column(String(36), ForeignKey("telemetry_packages.id", ondelete="CASCADE"), nullable=False)

    physical_cores = Column(Integer)
    logical_cores = Column(Integer)
    frequency_current_mhz = Column(Float)
    frequency_min_mhz = Column(Float)
    frequency_max_mhz = Column(Float)
    usage_percent = Column(Float)
    usage_per_core = Column(JSON)  # List of percentages
    user_percent = Column(Float)
    system_percent = Column(Float)
    idle_percent = Column(Float)
    iowait_percent = Column(Float)
    temperature_celsius = Column(Float)
    load_average_1min = Column(Float)
    load_average_5min = Column(Float)
    load_average_15min = Column(Float)
    is_throttled = Column(Boolean)
    is_high_load = Column(Boolean)
    is_overheating = Column(Boolean)

    package = relationship("TelemetryPackage", back_populates="cpu")


class MemoryTelemetry(Base):
    """Memory telemetry data."""

    __tablename__ = "memory_telemetry"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    package_id = Column(String(36), ForeignKey("telemetry_packages.id", ondelete="CASCADE"), nullable=False)

    ram_total_bytes = Column(Integer)
    ram_available_bytes = Column(Integer)
    ram_used_bytes = Column(Integer)
    ram_percent_used = Column(Float)
    ram_cached_bytes = Column(Integer)
    ram_buffers_bytes = Column(Integer)
    swap_total_bytes = Column(Integer)
    swap_used_bytes = Column(Integer)
    swap_free_bytes = Column(Integer)
    swap_percent_used = Column(Float)
    swap_sin_bytes = Column(Integer)
    swap_sout_bytes = Column(Integer)
    is_memory_pressure = Column(Boolean)
    is_swap_heavy = Column(Boolean)

    package = relationship("TelemetryPackage", back_populates="memory")


class BatteryTelemetry(Base):
    """Battery telemetry data."""

    __tablename__ = "battery_telemetry"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    package_id = Column(String(36), ForeignKey("telemetry_packages.id", ondelete="CASCADE"), nullable=False)

    percent = Column(Float)
    power_plugged = Column(Boolean)
    seconds_left = Column(Integer)
    is_charging = Column(Boolean)
    is_full = Column(Boolean)
    is_critical = Column(Boolean)

    package = relationship("TelemetryPackage", back_populates="battery")


class SmartTelemetry(Base):
    """SMART disk telemetry data."""

    __tablename__ = "smart_telemetry"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    package_id = Column(String(36), ForeignKey("telemetry_packages.id", ondelete="CASCADE"), nullable=False)

    device = Column(String(255))
    model = Column(String(255))
    serial = Column(String(255))
    firmware = Column(String(255))
    capacity_bytes = Column(Integer)
    smart_passed = Column(Boolean)
    temperature_celsius = Column(Float)
    power_on_hours = Column(Integer)
    power_cycle_count = Column(Integer)
    health_indicators = Column(JSON)  # Dict of health indicators
    nvme_percentage_used = Column(Integer)
    nvme_available_spare = Column(Integer)
    nvme_available_spare_threshold = Column(Integer)
    nvme_media_errors = Column(Integer)
    is_ssd = Column(Boolean)
    is_nvme = Column(Boolean)

    package = relationship("TelemetryPackage", back_populates="smart")


class NetworkTelemetry(Base):
    """Network telemetry data."""

    __tablename__ = "network_telemetry"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    package_id = Column(String(36), ForeignKey("telemetry_packages.id", ondelete="CASCADE"), nullable=False)

    bytes_sent = Column(Integer)
    bytes_recv = Column(Integer)
    packets_sent = Column(Integer)
    packets_recv = Column(Integer)
    errors_in = Column(Integer)
    errors_out = Column(Integer)
    drops_in = Column(Integer)
    drops_out = Column(Integer)
    interfaces = Column(JSON)  # List of interface details
    has_errors = Column(Boolean)
    has_drops = Column(Boolean)

    package = relationship("TelemetryPackage", back_populates="network")
