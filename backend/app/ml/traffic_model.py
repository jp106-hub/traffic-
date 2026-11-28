import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from app.models.traffic import TrafficRecord
from app.models.weather import WeatherRecord
from app.models.city import CityZone
from app.ml import SAVED_MODELS_DIR

MODEL_FILE = os.path.join(SAVED_MODELS_DIR, "traffic_pipeline.joblib")

WEATHER_MAP = {
    "clear": 0,
    "sunny": 0,
    "partly cloudy": 1,
    "cloudy": 2,
    "foggy": 3,
    "rainy": 4,
    "heavy rain": 5,
    "storm": 6,
}

CONGESTION_LEVELS = ["low", "moderate", "high", "severe"]
CONGESTION_TO_INT = {lvl: i for i, lvl in enumerate(CONGESTION_LEVELS)}
INT_TO_CONGESTION = {i: lvl for i, lvl in enumerate(CONGESTION_LEVELS)}


def extract_traffic_features(records, weather_by_zone_hour=None) -> pd.DataFrame:
    rows = []
    for r in records:
        ts = r.timestamp or datetime.now(timezone.utc)
        hour = ts.hour
        dow = ts.weekday()
        is_weekend = 1 if dow >= 5 else 0
        zone_id = r.zone_id

        # Weather condition feature
        w_code = 0
        if weather_by_zone_hour and (zone_id, hour) in weather_by_zone_hour:
            cond = str(weather_by_zone_hour[(zone_id, hour)]).lower()
            w_code = WEATHER_MAP.get(cond, 1)

        congestion_int = CONGESTION_TO_INT.get(r.congestion_level.lower(), 0) if r.congestion_level else 0
        vehicle_count = r.vehicle_count if r.vehicle_count is not None else 500
        avg_speed = r.avg_speed if r.avg_speed is not None else 45.0

        rows.append({
            "zone_id": zone_id,
            "hour": hour,
            "day_of_week": dow,
            "is_weekend": is_weekend,
            "weather_condition": w_code,
            "avg_speed": avg_speed,
            "vehicle_count": vehicle_count,
            "congestion_level_int": congestion_int,
        })

    return pd.DataFrame(rows)


def train_traffic_pipeline(db: Session) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    records = db.query(TrafficRecord).all()

    # Pre-fetch weather if available
    weather_records = db.query(WeatherRecord).all()
    weather_dict = {}
    for wr in weather_records:
        if wr.timestamp:
            weather_dict[(wr.zone_id, wr.timestamp.hour)] = wr.weather_condition

    df = extract_traffic_features(records, weather_dict)

    # If seeded records are small, generate synthetic augmentations from realistic distributions
    if len(df) < 100:
        zones = db.query(CityZone).all()
        zone_ids = [z.id for z in zones] or [1, 2, 3, 4, 5, 6, 7, 8]
        synth_rows = []
        for z_id in zone_ids:
            for day in range(7):
                for h in range(24):
                    is_wknd = 1 if day >= 5 else 0
                    # Rush hour multipliers
                    rush = 1.8 if (7 <= h <= 9 or 16 <= h <= 19) and not is_wknd else (0.4 if h < 6 else 1.0)
                    base_vol = 1200 if z_id in [1, 2] else 750
                    v_count = int(np.random.normal(base_vol * rush, 150))
                    v_count = max(50, v_count)

                    if v_count > 1800:
                        cong = 3  # severe
                        spd = max(10, np.random.normal(18, 4))
                    elif v_count > 1200:
                        cong = 2  # high
                        spd = max(18, np.random.normal(30, 5))
                    elif v_count > 700:
                        cong = 1  # moderate
                        spd = max(28, np.random.normal(45, 6))
                    else:
                        cong = 0  # low
                        spd = max(40, np.random.normal(60, 7))

                    synth_rows.append({
                        "zone_id": z_id,
                        "hour": h,
                        "day_of_week": day,
                        "is_weekend": is_wknd,
                        "weather_condition": np.random.choice([0, 1, 2, 4], p=[0.6, 0.2, 0.15, 0.05]),
                        "avg_speed": float(spd),
                        "vehicle_count": v_count,
                        "congestion_level_int": cong,
                    })
        synth_df = pd.DataFrame(synth_rows)
        df = pd.concat([df, synth_df], ignore_index=True) if len(df) > 0 else synth_df

    feature_cols = ["zone_id", "hour", "day_of_week", "is_weekend", "weather_condition"]
    X = df[feature_cols]
    y_volume = df["vehicle_count"]
    y_cong = df["congestion_level_int"]

    X_train, X_test, y_vol_train, y_vol_test, y_cg_train, y_cg_test = train_test_split(
        X, y_volume, y_cong, test_size=0.2, random_state=42
    )

    # 1. Regressor for Vehicle Volume
    regressor = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)
    regressor.fit(X_train, y_vol_train)
    vol_preds = regressor.predict(X_test)

    mae = float(mean_absolute_error(y_vol_test, vol_preds))
    mse = float(mean_squared_error(y_vol_test, vol_preds))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y_vol_test, vol_preds))

    # 2. Classifier for Congestion Level
    classifier = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    classifier.fit(X_train, y_cg_train)
    cg_preds = classifier.predict(X_test)

    acc = float(accuracy_score(y_cg_test, cg_preds))
    prec = float(precision_score(y_cg_test, cg_preds, average="weighted", zero_division=0))
    rec = float(recall_score(y_cg_test, cg_preds, average="weighted", zero_division=0))
    f1 = float(f1_score(y_cg_test, cg_preds, average="weighted", zero_division=0))
    cm = confusion_matrix(y_cg_test, cg_preds).tolist()

    pipeline_artifact = {
        "regressor": regressor,
        "classifier": classifier,
        "feature_cols": feature_cols,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "volume_regression": {"mae": round(mae, 2), "rmse": round(rmse, 2), "r2": round(r2, 4)},
            "congestion_classification": {
                "accuracy": round(acc, 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "confusion_matrix": cm,
            },
        },
    }

    joblib.dump(pipeline_artifact, MODEL_FILE)

    summary_metrics = {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "r2_score": round(r2, 4),
        "accuracy_score": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "dataset_size": len(df),
    }

    return pipeline_artifact, summary_metrics


def predict_traffic(
    zone_id: int,
    target_dt: Optional[datetime] = None,
    weather_cond: str = "Clear",
    avg_speed: Optional[float] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    if not os.path.exists(MODEL_FILE):
        if db:
            train_traffic_pipeline(db)
        else:
            raise FileNotFoundError("Traffic model artifact not found. Please train first.")

    artifact = joblib.load(MODEL_FILE)
    regressor = artifact["regressor"]
    classifier = artifact["classifier"]

    dt = target_dt or (datetime.now(timezone.utc) + timedelta(hours=1))
    hour = dt.hour
    dow = dt.weekday()
    is_weekend = 1 if dow >= 5 else 0
    w_code = WEATHER_MAP.get(weather_cond.lower(), 0)

    input_data = pd.DataFrame([{
        "zone_id": zone_id,
        "hour": hour,
        "day_of_week": dow,
        "is_weekend": is_weekend,
        "weather_condition": w_code,
    }])

    predicted_vol = float(regressor.predict(input_data)[0])
    predicted_cg_idx = int(classifier.predict(input_data)[0])
    congestion_label = INT_TO_CONGESTION.get(predicted_cg_idx, "moderate")

    # Get class probabilities
    probs = classifier.predict_proba(input_data)[0]
    confidence = float(np.max(probs))

    # Advisory generation
    if congestion_label in ["high", "severe"]:
        advisory = f"High congestion predicted ({int(predicted_vol)} vehicles). Suggest dynamic signal timing & divert traffic to alternate corridors."
    elif congestion_label == "moderate":
        advisory = f"Moderate traffic flow ({int(predicted_vol)} vehicles). Flow remains within nominal arterial capacity."
    else:
        advisory = f"Clear road conditions anticipated ({int(predicted_vol)} vehicles). No routing adjustments required."

    return {
        "zone_id": zone_id,
        "target_timestamp": dt,
        "predicted_vehicle_count": int(predicted_vol),
        "predicted_congestion_level": congestion_label,
        "confidence_score": round(confidence, 3),
        "factors": {
            "hour": hour,
            "day_of_week": dow,
            "is_weekend": bool(is_weekend),
            "weather_condition": weather_cond,
        },
        "advisory": advisory,
    }
