import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.ml_model import MLModel, MLPrediction, MLTrainingRun
from app.models.city import CityZone
from app.schemas.prediction import (
    MLModelResponse,
    TrainRequest,
    TrainResponse,
    TrafficPredictRequest,
    TrafficPredictResponse,
    PollutionPredictRequest,
    PollutionPredictResponse,
    ElectricityPredictRequest,
    ElectricityPredictResponse,
    WaterPredictRequest,
    WaterPredictResponse,
    HotspotCluster,
)
from app.ml.trainer import run_training_pipeline
from app.ml.traffic_model import predict_traffic
from app.ml.air_quality_model import predict_air_quality
from app.ml.electricity_model import predict_electricity
from app.ml.water_model import predict_water
from app.ml.hotspots_model import get_accident_hotspots

router = APIRouter(prefix="/predictions", tags=["Predictions & Machine Learning"])


@router.get("/models", response_model=List[MLModelResponse])
def get_trained_models(db: Session = Depends(get_db)):
    models = db.query(MLModel).all()
    # If no models found, trigger auto-training once
    if not models:
        run_training_pipeline(db, target="all")
        models = db.query(MLModel).all()

    result = []
    for m in models:
        # Load latest metrics from training run if available
        latest_run = (
            db.query(MLTrainingRun)
            .filter(MLTrainingRun.model_id == m.id)
            .order_by(MLTrainingRun.completed_at.desc())
            .first()
        )
        metrics_dict = None
        if latest_run and latest_run.metrics:
            try:
                metrics_dict = json.loads(latest_run.metrics)
            except Exception:
                metrics_dict = {}

        result.append(
            MLModelResponse(
                id=m.id,
                name=m.name,
                model_type=m.model_type,
                target_variable=m.target_variable,
                algorithm=m.algorithm,
                accuracy_score=m.accuracy_score,
                mae=m.mae,
                rmse=m.rmse,
                r2_score=m.r2_score,
                model_path=m.model_path,
                is_active=m.is_active if m.is_active is not None else True,
                trained_at=m.trained_at,
                created_at=m.created_at,
                metrics_summary=metrics_dict,
            )
        )
    return result


@router.post("/train", response_model=TrainResponse)
def trigger_model_training(req: TrainRequest, db: Session = Depends(get_db)):
    try:
        report = run_training_pipeline(db, target=req.target)
        return TrainResponse(
            target=req.target,
            status=report["status"],
            training_duration_seconds=report["training_duration_seconds"],
            dataset_size=report["dataset_size"],
            models_trained=report["models_trained"],
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Training pipeline execution failed: {str(e)}",
        )


@router.post("/traffic", response_model=TrafficPredictResponse)
def forecast_traffic(req: TrafficPredictRequest, db: Session = Depends(get_db)):
    zone = db.query(CityZone).filter(CityZone.id == req.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail=f"City zone with id {req.zone_id} not found")

    res = predict_traffic(
        zone_id=req.zone_id,
        target_dt=req.timestamp,
        weather_cond=req.weather_condition or "Clear",
        avg_speed=req.avg_speed,
        db=db,
    )

    # Save prediction history
    model_entry = db.query(MLModel).filter(MLModel.name.like("%Traffic%")).first()
    if model_entry:
        pred_record = MLPrediction(
            model_id=model_entry.id,
            input_data=json.dumps({"zone_id": req.zone_id, "weather": req.weather_condition}),
            predicted_value=float(res["predicted_vehicle_count"]),
            prediction_type="traffic_volume",
            created_at=datetime.now(timezone.utc),
        )
        db.add(pred_record)
        db.commit()

    return TrafficPredictResponse(
        zone_id=zone.id,
        zone_name=zone.name,
        target_timestamp=res["target_timestamp"],
        predicted_vehicle_count=res["predicted_vehicle_count"],
        predicted_congestion_level=res["predicted_congestion_level"],
        confidence_score=res["confidence_score"],
        factors=res["factors"],
        advisory=res["advisory"],
    )


@router.post("/pollution", response_model=PollutionPredictResponse)
def forecast_pollution(req: PollutionPredictRequest, db: Session = Depends(get_db)):
    zone = db.query(CityZone).filter(CityZone.id == req.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail=f"City zone with id {req.zone_id} not found")

    res = predict_air_quality(zone_id=req.zone_id, hours_ahead=req.hours_ahead, db=db)

    # Save prediction history
    model_entry = db.query(MLModel).filter(MLModel.name.like("%AQI%")).first()
    if model_entry and res["forecast"]:
        pred_record = MLPrediction(
            model_id=model_entry.id,
            input_data=json.dumps({"zone_id": req.zone_id, "hours_ahead": req.hours_ahead}),
            predicted_value=float(res["forecast"][0]["predicted_aqi"]),
            prediction_type="air_quality_aqi",
            created_at=datetime.now(timezone.utc),
        )
        db.add(pred_record)
        db.commit()

    return PollutionPredictResponse(**res)


@router.post("/electricity", response_model=ElectricityPredictResponse)
def forecast_electricity(req: ElectricityPredictRequest, db: Session = Depends(get_db)):
    zone = db.query(CityZone).filter(CityZone.id == req.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail=f"City zone with id {req.zone_id} not found")

    res = predict_electricity(
        zone_id=req.zone_id,
        hours_ahead=req.hours_ahead,
        ambient_temp_c=req.ambient_temp_c,
        db=db,
    )

    # Save prediction history
    model_entry = db.query(MLModel).filter(MLModel.name.like("%Power%")).first()
    if model_entry and res["forecast"]:
        pred_record = MLPrediction(
            model_id=model_entry.id,
            input_data=json.dumps({"zone_id": req.zone_id, "hours_ahead": req.hours_ahead}),
            predicted_value=float(res["forecast"][0]["predicted_consumption_kwh"]),
            prediction_type="electricity_kwh",
            created_at=datetime.now(timezone.utc),
        )
        db.add(pred_record)
        db.commit()

    return ElectricityPredictResponse(**res)


@router.post("/water", response_model=WaterPredictResponse)
def forecast_water(req: WaterPredictRequest, db: Session = Depends(get_db)):
    zone = db.query(CityZone).filter(CityZone.id == req.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail=f"City zone with id {req.zone_id} not found")

    res = predict_water(
        zone_id=req.zone_id,
        hours_ahead=req.hours_ahead,
        current_flow_liters=req.current_flow_liters,
        db=db,
    )

    # Save prediction history
    model_entry = db.query(MLModel).filter(MLModel.name.like("%Hydraulic%")).first()
    if model_entry and res["forecast"]:
        pred_record = MLPrediction(
            model_id=model_entry.id,
            input_data=json.dumps({"zone_id": req.zone_id, "hours_ahead": req.hours_ahead}),
            predicted_value=float(res["forecast"][0]["predicted_consumption_liters"]),
            prediction_type="water_consumption_liters",
            created_at=datetime.now(timezone.utc),
        )
        db.add(pred_record)
        db.commit()

    return WaterPredictResponse(**res)


@router.get("/hotspots", response_model=List[HotspotCluster])
def get_hotspots(db: Session = Depends(get_db)):
    clusters = get_accident_hotspots(db)
    return clusters
