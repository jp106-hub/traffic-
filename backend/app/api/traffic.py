from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.core.database import get_db
from app.models.traffic import TrafficRecord
from app.schemas.traffic import TrafficRecordCreate, TrafficRecordUpdate, TrafficRecordResponse, TrafficSummary

router = APIRouter(prefix="/traffic", tags=["Traffic"])


@router.get("/summary", response_model=TrafficSummary)
def get_traffic_summary(zone_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(TrafficRecord)
    if zone_id:
        query = query.filter(TrafficRecord.zone_id == zone_id)

    total = query.count()
    if total == 0:
        return TrafficSummary(total_records=0)

    avg_vehicles = query.with_entities(func.avg(TrafficRecord.vehicle_count)).scalar()
    avg_spd = query.with_entities(func.avg(TrafficRecord.avg_speed)).scalar()

    # Congestion distribution
    dist = {}
    for level in ["low", "moderate", "high", "severe"]:
        c = query.filter(TrafficRecord.congestion_level == level).count()
        dist[level] = c

    return TrafficSummary(
        total_records=total,
        avg_vehicle_count=round(float(avg_vehicles), 1) if avg_vehicles else None,
        avg_speed=round(float(avg_spd), 1) if avg_spd else None,
        congestion_distribution=dist,
    )


@router.get("", response_model=List[TrafficRecordResponse])
def get_traffic_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    congestion_level: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(TrafficRecord)
    if zone_id:
        query = query.filter(TrafficRecord.zone_id == zone_id)
    if congestion_level:
        query = query.filter(TrafficRecord.congestion_level == congestion_level)
    return query.order_by(TrafficRecord.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=TrafficRecordResponse)
def get_traffic_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(TrafficRecord).filter(TrafficRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Traffic record not found")
    return rec


@router.post("", response_model=TrafficRecordResponse, status_code=status.HTTP_201_CREATED)
def create_traffic_record(rec_in: TrafficRecordCreate, db: Session = Depends(get_db)):
    rec = TrafficRecord(**rec_in.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=TrafficRecordResponse)
def update_traffic_record(record_id: int, rec_in: TrafficRecordUpdate, db: Session = Depends(get_db)):
    rec = db.query(TrafficRecord).filter(TrafficRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Traffic record not found")
    for key, value in rec_in.model_dump(exclude_unset=True).items():
        setattr(rec, key, value)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}")
def delete_traffic_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(TrafficRecord).filter(TrafficRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Traffic record not found")
    db.delete(rec)
    db.commit()
    return {"message": "Traffic record deleted successfully"}
