from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from datetime import datetime, timezone
from app.core.database import Base


class WaterRecord(Base):
    __tablename__ = "water_records"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("city_zones.id"), nullable=False)
    consumption_liters = Column(Float, nullable=True)
    tank_level_percent = Column(Float, nullable=True)
    water_quality_index = Column(Float, nullable=True)
    ph_level = Column(Float, nullable=True)
    turbidity = Column(Float, nullable=True)
    supply_status = Column(String(50), default="normal")
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_simulated = Column(Boolean, default=False)
