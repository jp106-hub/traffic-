from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class IncidentBase(BaseModel):
    zone_id: int
    title: str
    description: Optional[str] = None
    severity: Optional[str] = "low"
    incident_type: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    reported_by: Optional[str] = None
    status: Optional[str] = "reported"
    assigned_to: Optional[str] = None


class AccidentReportCreate(IncidentBase):
    accident_type: Optional[str] = None
    casualties: Optional[int] = 0
    injuries: Optional[int] = 0


class AccidentReportUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    response_time_minutes: Optional[float] = None


class AccidentReportResponse(BaseModel):
    id: int
    zone_id: int
    title: str
    description: Optional[str] = None
    severity: str
    accident_type: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    casualties: int = 0
    injuries: int = 0
    reported_by: Optional[str] = None
    status: str
    assigned_to: Optional[str] = None
    response_time_minutes: Optional[float] = None
    timestamp: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class EmergencyIncidentCreate(IncidentBase):
    pass


class EmergencyIncidentResponse(BaseModel):
    id: int
    zone_id: int
    incident_type: Optional[str] = None
    severity: str
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: str
    reported_by: Optional[str] = None
    assigned_to: Optional[str] = None
    timestamp: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StatusUpdate(BaseModel):
    status: str
