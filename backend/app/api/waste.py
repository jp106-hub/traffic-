from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.core.database import get_db
from app.models.waste import WasteRecord
from app.schemas.waste import WasteRecordCreate, WasteRecordUpdate, WasteRecordResponse, WasteSummary

router = APIRouter(prefix="/waste", tags=["Waste Management"])


@router.get("/summary", response_model=WasteSummary)
def get_waste_summary(zone_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(WasteRecord)
    if zone_id:
        query = query.filter(WasteRecord.zone_id == zone_id)

    total = query.count()
    if total == 0:
        return WasteSummary(total_records=0)

    total_kg = query.with_entities(func.sum(WasteRecord.quantity_kg)).scalar()
    avg_kg = query.with_entities(func.avg(WasteRecord.quantity_kg)).scalar()

    type_dist = {}
    for wt in ["organic", "recyclable", "hazardous", "general"]:
        type_dist[wt] = query.filter(WasteRecord.waste_type == wt).count()

    status_dist = {}
    for st in ["completed", "in_progress", "pending"]:
        status_dist[st] = query.filter(WasteRecord.collection_status == st).count()

    return WasteSummary(
        total_records=total,
        total_quantity_kg=round(float(total_kg), 2) if total_kg else 0.0,
        avg_quantity_kg=round(float(avg_kg), 2) if avg_kg else None,
        type_distribution=type_dist,
        collection_status_distribution=status_dist,
    )


@router.get("", response_model=List[WasteRecordResponse])
def get_waste_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    waste_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(WasteRecord)
    if zone_id:
        query = query.filter(WasteRecord.zone_id == zone_id)
    if waste_type:
        query = query.filter(WasteRecord.waste_type == waste_type)
    return query.order_by(WasteRecord.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=WasteRecordResponse)
def get_waste_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(WasteRecord).filter(WasteRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Waste record not found")
    return rec


@router.post("", response_model=WasteRecordResponse, status_code=status.HTTP_201_CREATED)
def create_waste_record(rec_in: WasteRecordCreate, db: Session = Depends(get_db)):
    rec = WasteRecord(**rec_in.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=WasteRecordResponse)
def update_waste_record(record_id: int, rec_in: WasteRecordUpdate, db: Session = Depends(get_db)):
    rec = db.query(WasteRecord).filter(WasteRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Waste record not found")
    for key, value in rec_in.model_dump(exclude_unset=True).items():
        setattr(rec, key, value)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}")
def delete_waste_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(WasteRecord).filter(WasteRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Waste record not found")
    db.delete(rec)
    db.commit()
    return {"message": "Waste record deleted successfully"}
