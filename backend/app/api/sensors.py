from fastapi import APIRouter, Depends, HTTPException, Query, status, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from pydantic import BaseModel

from app.core.database import get_db
from app.models.sensor import SensorDevice, SensorReading
from app.models.notification import Notification
from app.schemas.sensor import (
    SensorDeviceCreate,
    SensorDeviceUpdate,
    SensorDeviceResponse,
    SensorReadingCreate,
    SensorReadingResponse,
)
from app.iot.simulator import sensor_simulator

router = APIRouter(prefix="/sensors", tags=["Sensors"])


class ExternalReadingPayload(BaseModel):
    reading_type: str
    value: float
    unit: Optional[str] = None
    is_simulated: Optional[bool] = False


class SimulatorStartPayload(BaseModel):
    interval_seconds: Optional[int] = 10


# ---------------------------------------------------------
# Simulator Controls
# ---------------------------------------------------------

@router.post("/simulator/start")
def start_simulator(payload: SimulatorStartPayload = Body(default=SimulatorStartPayload())):
    """Start automatic sensor telemetry generation (default interval: 10s)."""
    interval = payload.interval_seconds if payload and payload.interval_seconds else 10
    result = sensor_simulator.start(interval_seconds=interval)
    return result


@router.post("/simulator/stop")
def stop_simulator():
    """Stop automatic simulation."""
    result = sensor_simulator.stop()
    return result


@router.get("/simulator/status")
def get_simulator_status():
    """Check simulation status (running/stopped, readings generated count, last tick time)."""
    return sensor_simulator.get_status()


@router.post("/simulator/tick")
def tick_simulator(db: Session = Depends(get_db)):
    """Trigger a single simulated telemetry cycle immediately."""
    result = sensor_simulator.tick(db=db)
    return result


# ---------------------------------------------------------
# Sensor Device CRUD
# ---------------------------------------------------------

@router.get("", response_model=List[SensorDeviceResponse])
def get_sensors(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    zone_id: Optional[int] = None,
    sensor_type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(SensorDevice)
    if zone_id:
        query = query.filter(SensorDevice.zone_id == zone_id)
    if sensor_type:
        query = query.filter(SensorDevice.sensor_type == sensor_type)
    if status:
        query = query.filter(SensorDevice.status == status)
    return query.offset(skip).limit(limit).all()


@router.get("/readings/{sensor_id}", response_model=List[SensorReadingResponse])
def get_sensor_readings(
    sensor_id: int,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    sensor = db.query(SensorDevice).filter(SensorDevice.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.sensor_id == sensor_id)
        .order_by(SensorReading.timestamp.desc())
        .limit(limit)
        .all()
    )
    return readings


@router.post("/readings", response_model=SensorReadingResponse, status_code=status.HTTP_201_CREATED)
def add_sensor_reading(reading_in: SensorReadingCreate, db: Session = Depends(get_db)):
    reading = SensorReading(**reading_in.model_dump())
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


@router.post("/{sensor_id}/reading", response_model=SensorReadingResponse, status_code=status.HTTP_201_CREATED)
def ingest_sensor_reading(
    sensor_id: int,
    payload: ExternalReadingPayload,
    db: Session = Depends(get_db),
):
    """Ingest an external sensor reading (MQTT payload or HTTP POST)."""
    sensor = db.query(SensorDevice).filter(SensorDevice.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail=f"Sensor ID {sensor_id} not found")

    now = datetime.now(timezone.utc)
    sensor.last_reading_at = now
    sensor.status = "active"

    reading = SensorReading(
        sensor_id=sensor.id,
        reading_type=payload.reading_type,
        value=payload.value,
        unit=payload.unit,
        timestamp=now,
        is_simulated=payload.is_simulated or False,
    )
    db.add(reading)

    # Threshold checks for auto alerts
    val = payload.value
    rtype = payload.reading_type.lower()
    if rtype == "aqi" and val > 150:
        notif = Notification(
            title=f"External Ingest AQI Alert: {sensor.name}",
            message=f"Received external AQI telemetry of {val:.1f} on sensor {sensor.device_id}.",
            category="environment",
            severity="critical" if val > 200 else "high",
            is_read=False,
            created_at=now,
        )
        db.add(notif)
    elif "tank" in rtype and val < 15:
        notif = Notification(
            title=f"Low Water Level Ingest Alert: {sensor.name}",
            message=f"Reservoir tank level reported at {val:.1f}%.",
            category="water",
            severity="high",
            is_read=False,
            created_at=now,
        )
        db.add(notif)

    db.commit()
    db.refresh(reading)
    return reading


@router.get("/{sensor_id}", response_model=SensorDeviceResponse)
def get_sensor(sensor_id: int, db: Session = Depends(get_db)):
    sensor = db.query(SensorDevice).filter(SensorDevice.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


@router.post("", response_model=SensorDeviceResponse, status_code=status.HTTP_201_CREATED)
def create_sensor(sensor_in: SensorDeviceCreate, db: Session = Depends(get_db)):
    if db.query(SensorDevice).filter(SensorDevice.device_id == sensor_in.device_id).first():
        raise HTTPException(status_code=400, detail="Device ID already exists")
    sensor = SensorDevice(**sensor_in.model_dump())
    db.add(sensor)
    db.commit()
    db.refresh(sensor)
    return sensor


@router.put("/{sensor_id}", response_model=SensorDeviceResponse)
def update_sensor(sensor_id: int, sensor_in: SensorDeviceUpdate, db: Session = Depends(get_db)):
    sensor = db.query(SensorDevice).filter(SensorDevice.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    for key, value in sensor_in.model_dump(exclude_unset=True).items():
        setattr(sensor, key, value)
    db.commit()
    db.refresh(sensor)
    return sensor


@router.delete("/{sensor_id}")
def delete_sensor(sensor_id: int, db: Session = Depends(get_db)):
    sensor = db.query(SensorDevice).filter(SensorDevice.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    db.delete(sensor)
    db.commit()
    return {"message": "Sensor deleted successfully"}
