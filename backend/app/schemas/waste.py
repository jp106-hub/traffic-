from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class WasteRecordBase(BaseModel):
    zone_id: int
    waste_type: Optional[str] = "general"
    quantity_kg: Optional[float] = None
    collection_status: Optional[str] = "pending"
    vehicle_id: Optional[str] = None
    collector_name: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    collected_at: Optional[datetime] = None


class WasteRecordCreate(WasteRecordBase):
    pass


class WasteRecordUpdate(BaseModel):
    zone_id: Optional[int] = None
    waste_type: Optional[str] = None
    quantity_kg: Optional[float] = None
    collection_status: Optional[str] = None
    vehicle_id: Optional[str] = None
    collector_name: Optional[str] = None


class WasteRecordResponse(WasteRecordBase):
    id: int
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


class WasteSummary(BaseModel):
    total_records: int = 0
    total_quantity_kg: Optional[float] = None
    avg_quantity_kg: Optional[float] = None
    type_distribution: dict = {}
    collection_status_distribution: dict = {}
