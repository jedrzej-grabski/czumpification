from sqlalchemy import Column, String, DateTime, Float, Integer, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


class ClassificationResult(Base):
    """Stores classification results for devices."""

    __tablename__ = "classification_results"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id = Column(String(36), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)

    # Classification output
    needs_replacement = Column(Boolean, nullable=False)
    confidence_score = Column(Float)  # 0.0 - 1.0
    replacement_score = Column(Integer)  # 0-100, higher = more likely to need replacement

    # Factors that contributed to the decision
    factors = Column(JSON)  # Dict of factor -> contribution

    # Timing
    classified_at = Column(DateTime(timezone=True), server_default=func.now())
    classifier_version = Column(String(50))

    # Relationships
    device = relationship("Device", back_populates="classification_results")


class ClassificationConfig(Base):
    """Configuration for the classification system."""

    __tablename__ = "classification_config"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Threshold settings
    replacement_threshold_percent = Column(Float, default=30.0)
    """When this percentage of fleet needs replacement, trigger notification."""

    # Feature weights for classification (to be tuned)
    weight_battery_health = Column(Float, default=1.0)
    weight_disk_health = Column(Float, default=1.0)
    weight_cpu_performance = Column(Float, default=1.0)
    weight_memory_pressure = Column(Float, default=1.0)
    weight_device_age = Column(Float, default=1.0)

    # Thresholds for individual factors
    battery_critical_percent = Column(Float, default=50.0)
    """Battery health below this is concerning."""

    disk_power_on_hours_warning = Column(Integer, default=35000)
    """Hours of disk use that triggers warning."""

    cpu_throttle_frequency_percent = Column(Float, default=20.0)
    """How often CPU is throttled before flagging."""

    memory_pressure_frequency_percent = Column(Float, default=30.0)
    """How often memory is under pressure before flagging."""

    # Notification settings
    notification_enabled = Column(Boolean, default=True)
    notification_email = Column(String(255))
    notification_webhook_url = Column(Text)

    # Metadata
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    updated_by = Column(String(255))
