import os
import time
import json
from datetime import datetime, timezone
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.models.ml_model import MLModel, MLTrainingRun
from app.ml.traffic_model import train_traffic_pipeline
from app.ml.air_quality_model import train_air_quality_pipeline
from app.ml.electricity_model import train_electricity_pipeline
from app.ml.water_model import train_water_pipeline
from app.ml.hotspots_model import train_hotspots_pipeline
from app.ml import SAVED_MODELS_DIR

TARGET_CONFIGS = {
    "traffic": {
        "name": "Traffic Flow & Congestion Forecaster",
        "model_type": "regression_and_classification",
        "target_variable": "vehicle_count, congestion_level",
        "algorithm": "Random Forest Ensemble (Regressor + Classifier)",
        "model_file": os.path.join(SAVED_MODELS_DIR, "traffic_pipeline.joblib"),
        "train_fn": train_traffic_pipeline,
    },
    "air_quality": {
        "name": "AQI & PM2.5 Microclimate Forecaster",
        "model_type": "time_series_regression",
        "target_variable": "aqi, pm25",
        "algorithm": "Random Forest Regressor + Ridge Baseline",
        "model_file": os.path.join(SAVED_MODELS_DIR, "air_quality_pipeline.joblib"),
        "train_fn": train_air_quality_pipeline,
    },
    "electricity": {
        "name": "Substation Power Demand & Peak Load Forecaster",
        "model_type": "load_forecasting_regression",
        "target_variable": "consumption_kwh, peak_load_kw",
        "algorithm": "Gradient / Random Forest Regressor",
        "model_file": os.path.join(SAVED_MODELS_DIR, "electricity_pipeline.joblib"),
        "train_fn": train_electricity_pipeline,
    },
    "water": {
        "name": "Municipal Hydraulic Demand & Leakage Detector",
        "model_type": "anomaly_detection_and_regression",
        "target_variable": "consumption_liters, is_anomaly",
        "algorithm": "Isolation Forest + Random Forest Regressor",
        "model_file": os.path.join(SAVED_MODELS_DIR, "water_pipeline.joblib"),
        "train_fn": train_water_pipeline,
    },
    "hotspots": {
        "name": "Emergency Collision Hotspot & Severity Classifier",
        "model_type": "spatial_clustering_and_classification",
        "target_variable": "geographic_clusters, incident_severity",
        "algorithm": "K-Means Spatial Clustering + Random Forest Classifier",
        "model_file": os.path.join(SAVED_MODELS_DIR, "hotspots_pipeline.joblib"),
        "train_fn": train_hotspots_pipeline,
    },
}


def run_training_pipeline(db: Session, target: str = "all") -> Dict[str, Any]:
    targets_to_run = (
        list(TARGET_CONFIGS.keys())
        if target.lower() in ["all", "everything"]
        else [target.lower()]
    )

    trained_models_summary = []
    total_start = time.time()
    total_samples = 0

    for tgt in targets_to_run:
        if tgt not in TARGET_CONFIGS:
            continue

        cfg = TARGET_CONFIGS[tgt]
        start_time = time.time()
        start_dt = datetime.now(timezone.utc)

        # Execute training function
        _, metrics = cfg["train_fn"](db)
        duration = round(time.time() - start_time, 2)
        dataset_size = metrics.get("dataset_size", 0)
        total_samples += dataset_size

        # Find or create MLModel in DB
        db_model = db.query(MLModel).filter(MLModel.name == cfg["name"]).first()
        if not db_model:
            db_model = MLModel(
                name=cfg["name"],
                model_type=cfg["model_type"],
                target_variable=cfg["target_variable"],
                algorithm=cfg["algorithm"],
                model_path=cfg["model_file"],
                is_active=True,
            )
            db.add(db_model)
            db.commit()
            db.refresh(db_model)

        # Update metrics & trained timestamp
        db_model.mae = metrics.get("mae")
        db_model.rmse = metrics.get("rmse")
        db_model.r2_score = metrics.get("r2_score")
        db_model.accuracy_score = metrics.get("accuracy_score")
        db_model.trained_at = datetime.now(timezone.utc)
        db_model.is_active = True
        db.commit()
        db.refresh(db_model)

        # Record training run
        training_run = MLTrainingRun(
            model_id=db_model.id,
            dataset_size=dataset_size,
            training_duration_seconds=duration,
            metrics=json.dumps(metrics),
            status="completed",
            started_at=start_dt,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(training_run)
        db.commit()

        trained_models_summary.append({
            "target": tgt,
            "model_id": db_model.id,
            "name": cfg["name"],
            "algorithm": cfg["algorithm"],
            "duration_seconds": duration,
            "dataset_size": dataset_size,
            "metrics": metrics,
        })

    total_duration = round(time.time() - total_start, 2)

    return {
        "target": target,
        "status": "success",
        "training_duration_seconds": total_duration,
        "dataset_size": total_samples,
        "models_trained": trained_models_summary,
    }
