from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.city import CityZone
from app.schemas.city import CityZoneCreate, CityZoneUpdate, CityZoneResponse

router = APIRouter(prefix="/zones", tags=["City Zones"])


@router.get("", response_model=List[CityZoneResponse])
def get_zones(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    query = db.query(CityZone)
    if is_active is not None:
        query = query.filter(CityZone.is_active == is_active)
    return query.offset(skip).limit(limit).all()


@router.get("/{zone_id}", response_model=CityZoneResponse)
def get_zone(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(CityZone).filter(CityZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    return zone


@router.post("", response_model=CityZoneResponse, status_code=status.HTTP_201_CREATED)
def create_zone(zone_in: CityZoneCreate, db: Session = Depends(get_db)):
    if db.query(CityZone).filter(CityZone.code == zone_in.code).first():
        raise HTTPException(status_code=400, detail="Zone code already exists")
    zone = CityZone(**zone_in.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone


@router.put("/{zone_id}", response_model=CityZoneResponse)
def update_zone(zone_id: int, zone_in: CityZoneUpdate, db: Session = Depends(get_db)):
    zone = db.query(CityZone).filter(CityZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    for key, value in zone_in.model_dump(exclude_unset=True).items():
        setattr(zone, key, value)
    db.commit()
    db.refresh(zone)
    return zone


@router.delete("/{zone_id}")
def delete_zone(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(CityZone).filter(CityZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    db.delete(zone)
    db.commit()
    return {"message": "Zone deleted successfully"}
