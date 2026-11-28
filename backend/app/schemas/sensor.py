from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SensorDeviceBase(BaseModel):
    device_id: str
    name: str
    sensor_type: str
    zone_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: Optional[str] = "active"


class SensorDeviceCreate(SensorDeviceBase):
    pass


class SensorDeviceUpdate(BaseModel):
    name: Optional[str] = None
    sensor_type: Optional[str] = None
    zone_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: Optional[str] = None


class SensorDeviceResponse(SensorDeviceBase):
    id: int
    last_reading_at: Optional[datetime] = None
    installed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SensorReadingBase(BaseModel):
    sensor_id: int
    reading_type: str
    value: float
    unit: Optional[str] = None
    is_simulated: Optional[bool] = False


class SensorReadingCreate(SensorReadingBase):
    pass


class SensorReadingResponse(SensorReadingBase):
    id: int
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True
