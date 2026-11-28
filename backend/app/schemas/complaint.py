from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ComplaintBase(BaseModel):
    zone_id: int
    category: Optional[str] = None
    title: str
    description: Optional[str] = None
    priority: Optional[str] = "medium"


class ComplaintCreate(ComplaintBase):
    pass


class ComplaintUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    response: Optional[str] = None


class ComplaintResponse(ComplaintBase):
    id: int
    user_id: int
    status: str = "submitted"
    response: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
