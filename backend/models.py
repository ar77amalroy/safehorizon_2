from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Text,
    Date,
    Time,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    profile_image = Column(String(255), nullable=True)
    role = Column(String(20), default="USER", nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

    reports = relationship("AccidentReport", back_populates="user")


class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class AccidentRecord(Base):
    """Historical accidents from data.csv and admin-managed records."""

    __tablename__ = "accident_record"

    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    severity = Column(String(120), nullable=False)
    accident_date = Column(Date, nullable=True)
    accident_time = Column(Time, nullable=True)
    source = Column(String(32), default="csv")
    created_at = Column(DateTime, server_default=func.now())


class AccidentReport(Base):
    """User-submitted reports pending admin review."""

    __tablename__ = "accident_report"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    severity = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    image_path = Column(String(512), nullable=True)
    status = Column(String(20), default="pending", nullable=False)
    reported_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="reports")


class Zone(Base):
    __tablename__ = "zone"

    id = Column(Integer, primary_key=True, index=True)
    cluster_id = Column(Integer, nullable=False, index=True)
    centroid_lat = Column(Float, nullable=False)
    centroid_lon = Column(Float, nullable=False)
    radius_meters = Column(Float, nullable=False)
    polygon_json = Column(Text, nullable=False)
    accident_count = Column(Integer, nullable=False)
    area_sq_km = Column(Float, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    risk = relationship(
        "RiskScore",
        back_populates="zone",
        uselist=False,
        cascade="all, delete-orphan",
    )


class RiskScore(Base):
    __tablename__ = "risk_score"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("zone.id"), unique=True, nullable=False)
    risk_score = Column(String(20), nullable=False)
    density = Column(Float, nullable=False)

    zone = relationship("Zone", back_populates="risk")
