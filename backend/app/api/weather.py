from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.weather import WeatherRecord
from app.schemas.weather import WeatherRecordCreate, WeatherRecordUpdate, WeatherRecordResponse

router = APIRouter(prefix="/weather", tags=["Weather"])


@router.get("/current", response_model=Optional[WeatherRecordResponse])
def get_current_weather(zone_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(WeatherRecord)
    if zone_id:
        query = query.filter(WeatherRecord.zone_id == zone_id)
    rec = query.order_by(WeatherRecord.timestamp.desc()).first()
    if not rec:
        raise HTTPException(status_code=404, detail="No weather data available")
    return rec


@router.get("", response_model=List[WeatherRecordResponse])
def get_weather_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(WeatherRecord)
    if zone_id:
        query = query.filter(WeatherRecord.zone_id == zone_id)
    return query.order_by(WeatherRecord.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/{record_id}", response_model=WeatherRecordResponse)
def get_weather_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Weather record not found")
    return rec


@router.post("", response_model=WeatherRecordResponse, status_code=status.HTTP_201_CREATED)
def create_weather_record(rec_in: WeatherRecordCreate, db: Session = Depends(get_db)):
    rec = WeatherRecord(**rec_in.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=WeatherRecordResponse)
def update_weather_record(record_id: int, rec_in: WeatherRecordUpdate, db: Session = Depends(get_db)):
    rec = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Weather record not found")
    for key, value in rec_in.model_dump(exclude_unset=True).items():
        setattr(rec, key, value)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}")
def delete_weather_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Weather record not found")
    db.delete(rec)
    db.commit()
    return {"message": "Weather record deleted successfully"}
