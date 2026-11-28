from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from datetime import datetime, timezone
from app.core.database import Base


class WasteRecord(Base):
    __tablename__ = "waste_records"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("city_zones.id"), nullable=False)
    waste_type = Column(String(20), default="general")
    quantity_kg = Column(Float, nullable=True)
    collection_status = Column(String(50), default="pending")
    vehicle_id = Column(String(50), nullable=True)
    collector_name = Column(String(100), nullable=True)
    scheduled_at = Column(DateTime, nullable=True)
    collected_at = Column(DateTime, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class WasteCollection(Base):
    __tablename__ = "waste_collections"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("city_zones.id"), nullable=False)
    collection_date = Column(DateTime, nullable=False)
    total_kg = Column(Float, default=0)
    vehicle_id = Column(String(50), nullable=True)
    status = Column(String(50), default="scheduled")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
