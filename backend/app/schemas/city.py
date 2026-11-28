from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CityZoneBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_sq_km: Optional[float] = None
    population: Optional[int] = None
    zone_type: Optional[str] = None
    is_active: Optional[bool] = True


class CityZoneCreate(CityZoneBase):
    pass


class CityZoneUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_sq_km: Optional[float] = None
    population: Optional[int] = None
    zone_type: Optional[str] = None
    is_active: Optional[bool] = None


class CityZoneResponse(CityZoneBase):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
