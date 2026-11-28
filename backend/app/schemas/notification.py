from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class NotificationBase(BaseModel):
    title: str
    message: Optional[str] = None
    category: Optional[str] = None
    severity: Optional[str] = "info"
    user_id: Optional[int] = None


class NotificationCreate(NotificationBase):
    pass


class NotificationResponse(NotificationBase):
    id: int
    is_read: bool = False
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
