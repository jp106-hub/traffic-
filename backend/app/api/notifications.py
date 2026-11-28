from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.models.notification import Notification
from app.models.user import User
from app.schemas.notification import NotificationCreate, NotificationResponse
from app.api.deps import get_current_user, get_current_user_optional
from app.services.alert_service import alert_engine

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.post("/evaluate")
def evaluate_alerts(db: Session = Depends(get_db)):
    """Evaluate telemetry thresholds across city zones and trigger notifications."""
    result = alert_engine.evaluate_all(db)
    return result


@router.get("", response_model=List[NotificationResponse])
def get_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    unread_only: bool = False,
    severity: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    query = db.query(Notification)
    if current_user:
        query = query.filter(
            (Notification.user_id == current_user.id) | (Notification.user_id.is_(None))
        )
    if unread_only:
        query = query.filter(Notification.is_read == False)
    if severity and severity != "all":
        query = query.filter(Notification.severity == severity.lower())
    if category and category != "all":
        query = query.filter(Notification.category == category.lower())
    return query.order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()


@router.post("", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
def create_notification(notif_in: NotificationCreate, db: Session = Depends(get_db)):
    notif = Notification(**notif_in.model_dump())
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
@router.put("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif
