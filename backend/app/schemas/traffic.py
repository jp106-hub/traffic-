from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class TrafficRecordBase(BaseModel):
    zone_id: int
    vehicle_count: Optional[int] = None
    avg_speed: Optional[float] = None
    congestion_level: Optional[str] = "low"
    road_condition: Optional[str] = None
    incident_count: Optional[int] = 0
    is_simulated: Optional[bool] = False


class TrafficRecordCreate(TrafficRecordBase):
    pass


class TrafficRecordUpdate(BaseModel):
    zone_id: Optional[int] = None
    vehicle_count: Optional[int] = None
    avg_speed: Optional[float] = None
    congestion_level: Optional[str] = None
    road_condition: Optional[str] = None
    incident_count: Optional[int] = None


class TrafficRecordResponse(TrafficRecordBase):
    id: int
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


class TrafficSummary(BaseModel):
    total_records: int = 0
    avg_vehicle_count: Optional[float] = None
    avg_speed: Optional[float] = None
    congestion_distribution: dict = {}
