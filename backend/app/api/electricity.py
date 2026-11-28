from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.core.database import get_db
from app.models.electricity import ElectricityRecord
from app.schemas.electricity import ElectricityRecordCreate, ElectricityRecordUpdate, ElectricityRecordResponse, ElectricitySummary

router = APIRouter(prefix="/electricity", tags=["Electricity"])


@router.get("/summary", response_model=ElectricitySummary)
def get_electricity_summary(zone_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(ElectricityRecord)
    if zone_id:
        query = query.filter(ElectricityRecord.zone_id == zone_id)

    total = query.count()
    if total == 0:
        return ElectricitySummary(total_records=0)

    total_kwh = query.with_entities(func.sum(ElectricityRecord.consumption_kwh)).scalar()
    avg_kwh = query.with_entities(func.avg(ElectricityRecord.consumption_kwh)).scalar()
    total_cost = query.with_entities(func.sum(ElectricityRecord.cost)).scalar()
    avg_peak = query.with_entities(func.avg(ElectricityRecord.peak_load_kw)).scalar()

    return ElectricitySummary(
        total_records=total,
        total_consumption_kwh=round(float(total_kwh), 2) if total_kwh else 0.0,
        avg_consumption_kwh=round(float(avg_kwh), 2) if avg_kwh else None,
        total_cost=round(float(total_cost), 2) if total_cost else 0.0,
        avg_peak_load_kw=round(float(avg_peak), 2) if avg_peak else None,
    )


@router.get("", response_model=List[ElectricityRecordResponse])
def get_electricity_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(ElectricityRecord)
    if zone_id:
        query = query.filter(ElectricityRecord.zone_id == zone_id)
    return query.order_by(ElectricityRecord.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=ElectricityRecordResponse)
def get_electricity_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(ElectricityRecord).filter(ElectricityRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Electricity record not found")
    return rec


@router.post("", response_model=ElectricityRecordResponse, status_code=status.HTTP_201_CREATED)
def create_electricity_record(rec_in: ElectricityRecordCreate, db: Session = Depends(get_db)):
    rec = ElectricityRecord(**rec_in.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=ElectricityRecordResponse)
def update_electricity_record(record_id: int, rec_in: ElectricityRecordUpdate, db: Session = Depends(get_db)):
    rec = db.query(ElectricityRecord).filter(ElectricityRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Electricity record not found")
    for key, value in rec_in.model_dump(exclude_unset=True).items():
        setattr(rec, key, value)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}")
def delete_electricity_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(ElectricityRecord).filter(ElectricityRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Electricity record not found")
    db.delete(rec)
    db.commit()
    return {"message": "Electricity record deleted successfully"}
