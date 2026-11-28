from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Optional
from app.core.database import get_db
from app.models.emergency import AccidentReport, EmergencyIncident
from app.schemas.emergency import (
    AccidentReportCreate,
    AccidentReportUpdate,
    AccidentReportResponse,
    EmergencyIncidentCreate,
    EmergencyIncidentResponse,
    StatusUpdate,
)

router = APIRouter(prefix="/incidents", tags=["Incidents & Emergency"])


@router.get("", response_model=List[EmergencyIncidentResponse])
def get_incidents(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(EmergencyIncident)
    if zone_id:
        query = query.filter(EmergencyIncident.zone_id == zone_id)
    if status:
        query = query.filter(EmergencyIncident.status == status)
    return query.order_by(EmergencyIncident.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/accidents", response_model=List[AccidentReportResponse])
def get_accidents(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(AccidentReport)
    if zone_id:
        query = query.filter(AccidentReport.zone_id == zone_id)
    if status:
        query = query.filter(AccidentReport.status == status)
    return query.order_by(AccidentReport.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/{incident_id}", response_model=EmergencyIncidentResponse)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    return inc


@router.post("", response_model=EmergencyIncidentResponse, status_code=status.HTTP_201_CREATED)
def create_incident(inc_in: EmergencyIncidentCreate, db: Session = Depends(get_db)):
    inc = EmergencyIncident(**inc_in.model_dump())
    db.add(inc)
    db.commit()
    db.refresh(inc)
    return inc


@router.patch("/{incident_id}/status", response_model=EmergencyIncidentResponse)
def update_incident_status(incident_id: int, update: StatusUpdate, db: Session = Depends(get_db)):
    inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    inc.status = update.status
    if update.status in ["resolved", "closed"]:
        inc.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(inc)
    return inc


@router.delete("/{incident_id}")
def delete_incident(incident_id: int, db: Session = Depends(get_db)):
    inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    db.delete(inc)
    db.commit()
    return {"message": "Incident deleted successfully"}
