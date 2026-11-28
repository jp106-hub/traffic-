from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class PollutionRecordBase(BaseModel):
    zone_id: int
    aqi: Optional[float] = None
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    co2: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    ozone: Optional[float] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    is_simulated: Optional[bool] = False


class PollutionRecordCreate(PollutionRecordBase):
    pass


class PollutionRecordUpdate(BaseModel):
    zone_id: Optional[int] = None
    aqi: Optional[float] = None
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    co2: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    ozone: Optional[float] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None


class PollutionRecordResponse(PollutionRecordBase):
    id: int
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


class EnvironmentSummary(BaseModel):
    total_records: int = 0
    avg_aqi: Optional[float] = None
    avg_pm25: Optional[float] = None
    avg_temperature: Optional[float] = None
    avg_humidity: Optional[float] = None
