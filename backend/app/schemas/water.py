from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class WaterRecordBase(BaseModel):
    zone_id: int
    consumption_liters: Optional[float] = None
    tank_level_percent: Optional[float] = None
    water_quality_index: Optional[float] = None
    ph_level: Optional[float] = None
    turbidity: Optional[float] = None
    supply_status: Optional[str] = "normal"
    is_simulated: Optional[bool] = False


class WaterRecordCreate(WaterRecordBase):
    pass


class WaterRecordUpdate(BaseModel):
    zone_id: Optional[int] = None
    consumption_liters: Optional[float] = None
    tank_level_percent: Optional[float] = None
    water_quality_index: Optional[float] = None
    ph_level: Optional[float] = None
    turbidity: Optional[float] = None
    supply_status: Optional[str] = None


class WaterRecordResponse(WaterRecordBase):
    id: int
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


class WaterSummary(BaseModel):
    total_records: int = 0
    avg_consumption_liters: Optional[float] = None
    avg_tank_level: Optional[float] = None
    avg_water_quality: Optional[float] = None
    avg_ph: Optional[float] = None
