from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.core.database import get_db
from app.models.environment import PollutionRecord
from app.schemas.environment import PollutionRecordCreate, PollutionRecordUpdate, PollutionRecordResponse, EnvironmentSummary

router = APIRouter(prefix="/environment", tags=["Environment"])


@router.get("/summary", response_model=EnvironmentSummary)
def get_environment_summary(zone_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(PollutionRecord)
    if zone_id:
        query = query.filter(PollutionRecord.zone_id == zone_id)

    total = query.count()
    if total == 0:
        return EnvironmentSummary(total_records=0)

    avg_aqi = query.with_entities(func.avg(PollutionRecord.aqi)).scalar()
    avg_pm25 = query.with_entities(func.avg(PollutionRecord.pm25)).scalar()
    avg_temp = query.with_entities(func.avg(PollutionRecord.temperature)).scalar()
    avg_hum = query.with_entities(func.avg(PollutionRecord.humidity)).scalar()

    return EnvironmentSummary(
        total_records=total,
        avg_aqi=round(float(avg_aqi), 1) if avg_aqi else None,
        avg_pm25=round(float(avg_pm25), 1) if avg_pm25 else None,
        avg_temperature=round(float(avg_temp), 1) if avg_temp else None,
        avg_humidity=round(float(avg_hum), 1) if avg_hum else None,
    )


@router.get("", response_model=List[PollutionRecordResponse])
def get_pollution_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(PollutionRecord)
    if zone_id:
        query = query.filter(PollutionRecord.zone_id == zone_id)
    return query.order_by(PollutionRecord.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=PollutionRecordResponse)
def get_pollution_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(PollutionRecord).filter(PollutionRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Pollution record not found")
    return rec


@router.post("", response_model=PollutionRecordResponse, status_code=status.HTTP_201_CREATED)
def create_pollution_record(rec_in: PollutionRecordCreate, db: Session = Depends(get_db)):
    rec = PollutionRecord(**rec_in.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=PollutionRecordResponse)
def update_pollution_record(record_id: int, rec_in: PollutionRecordUpdate, db: Session = Depends(get_db)):
    rec = db.query(PollutionRecord).filter(PollutionRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Pollution record not found")
    for key, value in rec_in.model_dump(exclude_unset=True).items():
        setattr(rec, key, value)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}")
def delete_pollution_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(PollutionRecord).filter(PollutionRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Pollution record not found")
    db.delete(rec)
    db.commit()
    return {"message": "Pollution record deleted successfully"}
