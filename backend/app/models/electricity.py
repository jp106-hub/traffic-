from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from datetime import datetime, timezone
from app.core.database import Base


class ElectricityRecord(Base):
    __tablename__ = "electricity_records"

    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(Integer, ForeignKey("city_zones.id"), nullable=False)
    consumption_kwh = Column(Float, nullable=True)
    peak_load_kw = Column(Float, nullable=True)
    building_type = Column(String(50), nullable=True)
    meter_id = Column(String(100), nullable=True)
    cost = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_simulated = Column(Boolean, default=False)
