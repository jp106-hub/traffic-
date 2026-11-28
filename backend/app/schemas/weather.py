from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class WeatherRecordBase(BaseModel):
    zone_id: int
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    rainfall: Optional[float] = None
    pressure: Optional[float] = None
    visibility: Optional[float] = None
    weather_condition: Optional[str] = None
    forecast_data: Optional[str] = None
    is_simulated: Optional[bool] = False


class WeatherRecordCreate(WeatherRecordBase):
    pass


class WeatherRecordUpdate(BaseModel):
    zone_id: Optional[int] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    rainfall: Optional[float] = None
    pressure: Optional[float] = None
    visibility: Optional[float] = None
    weather_condition: Optional[str] = None
    forecast_data: Optional[str] = None


class WeatherRecordResponse(WeatherRecordBase):
    id: int
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True
