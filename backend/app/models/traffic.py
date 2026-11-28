from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from datetime import datetime, timezone
from app.core.database import Base


class TrafficRecord(Base):
    __tablename__ = "traffic_records"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("city_zones.id"), nullable=False)
    vehicle_count = Column(Integer, nullable=True)
    avg_speed = Column(Float, nullable=True)
    congestion_level = Column(String(20), default="low")
    road_condition = Column(String(50), nullable=True)
    incident_count = Column(Integer, default=0)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_simulated = Column(Boolean, default=False)
