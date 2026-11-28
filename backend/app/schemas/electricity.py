from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ElectricityRecordBase(BaseModel):
    zone_id: int
    consumption_kwh: Optional[float] = None
    peak_load_kw: Optional[float] = None
    building_type: Optional[str] = None
    meter_id: Optional[str] = None
    cost: Optional[float] = None
    is_simulated: Optional[bool] = False


class ElectricityRecordCreate(ElectricityRecordBase):
    pass


class ElectricityRecordUpdate(BaseModel):
    zone_id: Optional[int] = None
    consumption_kwh: Optional[float] = None
    peak_load_kw: Optional[float] = None
    building_type: Optional[str] = None
    meter_id: Optional[str] = None
    cost: Optional[float] = None


class ElectricityRecordResponse(ElectricityRecordBase):
    id: int
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


class ElectricitySummary(BaseModel):
    total_records: int = 0
    total_consumption_kwh: Optional[float] = None
    avg_consumption_kwh: Optional[float] = None
    total_cost: Optional[float] = None
    avg_peak_load_kw: Optional[float] = None
