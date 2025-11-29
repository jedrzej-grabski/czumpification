from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


class Device(Base):
    """Represents a monitored device in the fleet."""

    __tablename__ = "devices"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id = Column(String(255), unique=True, nullable=False, index=True)
    device_name = Column(String(255), nullable=False)

    # Device metadata
    hostname = Column(String(255))
    platform = Column(String(50))
    platform_version = Column(Text)
    architecture = Column(String(50))
    processor = Column(Text)

    # Status
    is_active = Column(Boolean, default=True)
    first_seen_at = Column(DateTime(timezone=True), server_default=func.now())
    last_seen_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Classification result (cached)
    needs_replacement = Column(Boolean, default=False)
    replacement_score = Column(Integer, default=0)  # 0-100 score
    last_classified_at = Column(DateTime(timezone=True))

    # Relationships
    telemetry_packages = relationship("TelemetryPackage", back_populates="device", cascade="all, delete-orphan")
    classification_results = relationship("ClassificationResult", back_populates="device", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Device {self.device_name} ({self.device_id})>"
