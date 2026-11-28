from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.core.database import get_db
from app.models.water import WaterRecord
from app.schemas.water import WaterRecordCreate, WaterRecordUpdate, WaterRecordResponse, WaterSummary

router = APIRouter(prefix="/water", tags=["Water"])


@router.get("/summary", response_model=WaterSummary)
def get_water_summary(zone_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(WaterRecord)
    if zone_id:
        query = query.filter(WaterRecord.zone_id == zone_id)

    total = query.count()
    if total == 0:
        return WaterSummary(total_records=0)

    avg_liters = query.with_entities(func.avg(WaterRecord.consumption_liters)).scalar()
    avg_tank = query.with_entities(func.avg(WaterRecord.tank_level_percent)).scalar()
    avg_wqi = query.with_entities(func.avg(WaterRecord.water_quality_index)).scalar()
    avg_ph = query.with_entities(func.avg(WaterRecord.ph_level)).scalar()

    return WaterSummary(
        total_records=total,
        avg_consumption_liters=round(float(avg_liters), 2) if avg_liters else None,
        avg_tank_level=round(float(avg_tank), 1) if avg_tank else None,
        avg_water_quality=round(float(avg_wqi), 1) if avg_wqi else None,
        avg_ph=round(float(avg_ph), 2) if avg_ph else None,
    )


@router.get("", response_model=List[WaterRecordResponse])
def get_water_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(WaterRecord)
    if zone_id:
        query = query.filter(WaterRecord.zone_id == zone_id)
    return query.order_by(WaterRecord.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=WaterRecordResponse)
def get_water_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(WaterRecord).filter(WaterRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Water record not found")
    return rec


@router.post("", response_model=WaterRecordResponse, status_code=status.HTTP_201_CREATED)
def create_water_record(rec_in: WaterRecordCreate, db: Session = Depends(get_db)):
    rec = WaterRecord(**rec_in.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=WaterRecordResponse)
def update_water_record(record_id: int, rec_in: WaterRecordUpdate, db: Session = Depends(get_db)):
    rec = db.query(WaterRecord).filter(WaterRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Water record not found")
    for key, value in rec_in.model_dump(exclude_unset=True).items():
        setattr(rec, key, value)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}")
def delete_water_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(WaterRecord).filter(WaterRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Water record not found")
    db.delete(rec)
    db.commit()
    return {"message": "Water record deleted successfully"}
