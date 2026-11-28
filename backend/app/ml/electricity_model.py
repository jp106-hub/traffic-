import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Tuple, Optional, List
from sqlalchemy.orm import Session
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.models.electricity import ElectricityRecord
from app.models.city import CityZone
from app.models.weather import WeatherRecord
from app.ml import SAVED_MODELS_DIR

MODEL_FILE = os.path.join(SAVED_MODELS_DIR, "electricity_pipeline.joblib")

BUILDING_TYPE_MAP = {
    "commercial": 0,
    "residential": 1,
    "industrial": 2,
    "municipal": 3,
    "institutional": 4,
}


def train_electricity_pipeline(db: Session) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    records = db.query(ElectricityRecord).all()

    rows = []
    for r in records:
        ts = r.timestamp or datetime.now(timezone.utc)
        btype = str(r.building_type or "Commercial").lower()
        rows.append({
            "zone_id": r.zone_id,
            "hour": ts.hour,
            "day_of_week": ts.weekday(),
            "is_weekend": 1 if ts.weekday() >= 5 else 0,
            "building_type": BUILDING_TYPE_MAP.get(btype, 0),
            "temperature": 22.0,  # nominal
            "consumption_kwh": r.consumption_kwh if r.consumption_kwh is not None else 350.0,
            "peak_load_kw": r.peak_load_kw if r.peak_load_kw is not None else 85.0,
        })

    df = pd.DataFrame(rows)

    if len(df) < 100:
        zones = db.query(CityZone).all()
        zone_ids = [z.id for z in zones] or [1, 2, 3, 4, 5, 6, 7, 8]
        synth_rows = []
        for z_id in zone_ids:
            b_code = 2 if z_id == 2 else (1 if z_id == 3 else 0)
            base_kwh = 1200 if b_code == 2 else (650 if b_code == 0 else 400)
            for d in range(14):
                for h in range(24):
                    is_wk = 1 if (d % 7) >= 5 else 0
                    temp = 20 + 8 * np.sin((h - 8) / 24 * 2 * np.pi) + np.random.normal(0, 1.5)

                    # AC/heating demand curve + commercial schedule
                    if b_code == 0:  # Commercial
                        load_mult = 1.9 if (9 <= h <= 18 and not is_wk) else 0.5
                    elif b_code == 1:  # Residential
                        load_mult = 1.7 if (6 <= h <= 9 or 18 <= h <= 23) else 0.7
                    else:  # Industrial
                        load_mult = 1.6 if (8 <= h <= 20) else 1.1

                    kwh = base_kwh * load_mult + (abs(temp - 21) * 15) + np.random.normal(0, 25)
                    kwh = max(80.0, kwh)
                    peak_kw = max(20.0, kwh * 0.28 + np.random.normal(0, 5))

                    synth_rows.append({
                        "zone_id": z_id,
                        "hour": h,
                        "day_of_week": d % 7,
                        "is_weekend": is_wk,
                        "building_type": b_code,
                        "temperature": round(temp, 1),
                        "consumption_kwh": round(kwh, 2),
                        "peak_load_kw": round(peak_kw, 2),
                    })
        synth_df = pd.DataFrame(synth_rows)
        df = pd.concat([df, synth_df], ignore_index=True) if len(df) > 0 else synth_df

    feature_cols = ["zone_id", "hour", "day_of_week", "is_weekend", "building_type", "temperature"]
    X = df[feature_cols]
    y_kwh = df["consumption_kwh"]
    y_peak = df["peak_load_kw"]

    X_train, X_test, y_kwh_tr, y_kwh_te, y_pk_tr, y_pk_te = train_test_split(
        X, y_kwh, y_peak, test_size=0.2, random_state=42
    )

    rf_kwh = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)
    rf_kwh.fit(X_train, y_kwh_tr)
    kwh_preds = rf_kwh.predict(X_test)

    rf_peak = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)
    rf_peak.fit(X_train, y_pk_tr)
    peak_preds = rf_peak.predict(X_test)

    mae = float(mean_absolute_error(y_kwh_te, kwh_preds))
    rmse = float(np.sqrt(mean_squared_error(y_kwh_te, kwh_preds)))
    r2 = float(r2_score(y_kwh_te, kwh_preds))

    pipeline_artifact = {
        "rf_kwh": rf_kwh,
        "rf_peak": rf_peak,
        "feature_cols": feature_cols,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "consumption": {"mae": round(mae, 2), "rmse": round(rmse, 2), "r2": round(r2, 4)},
            "peak_load": {
                "mae": round(float(mean_absolute_error(y_pk_te, peak_preds)), 2),
                "r2": round(float(r2_score(y_pk_te, peak_preds)), 4),
            },
        },
    }

    joblib.dump(pipeline_artifact, MODEL_FILE)

    summary_metrics = {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "r2_score": round(r2, 4),
        "accuracy_score": round(max(0.0, min(1.0, r2)), 4),
        "dataset_size": len(df),
    }

    return pipeline_artifact, summary_metrics


def predict_electricity(
    zone_id: int,
    hours_ahead: int = 24,
    ambient_temp_c: Optional[float] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    if not os.path.exists(MODEL_FILE):
        if db:
            train_electricity_pipeline(db)
        else:
            raise FileNotFoundError("Electricity model artifact not found. Please train first.")

    artifact = joblib.load(MODEL_FILE)
    rf_kwh = artifact["rf_kwh"]
    rf_peak = artifact["rf_peak"]

    zone_name = f"Zone {zone_id}"
    building_type_str = "Commercial"
    if db:
        zone = db.query(CityZone).filter(CityZone.id == zone_id).first()
        if zone:
            zone_name = zone.name
            if "industrial" in (zone.zone_type or "").lower():
                building_type_str = "Industrial"
            elif "residential" in (zone.zone_type or "").lower():
                building_type_str = "Residential"

    b_code = BUILDING_TYPE_MAP.get(building_type_str.lower(), 0)
    now = datetime.now(timezone.utc)
    forecast_points = []
    max_peak_kw = 0.0
    peak_timestamp = None
    total_kwh = 0.0

    for step in range(1, hours_ahead + 1):
        target_time = now + timedelta(hours=step)
        h = target_time.hour
        dow = target_time.weekday()
        is_wk = 1 if dow >= 5 else 0

        temp = ambient_temp_c if ambient_temp_c is not None else (21.0 + 7.0 * np.sin((h - 8) / 24 * 2 * np.pi))

        features = pd.DataFrame([{
            "zone_id": zone_id,
            "hour": h,
            "day_of_week": dow,
            "is_weekend": is_wk,
            "building_type": b_code,
            "temperature": temp,
        }])

        kwh = float(rf_kwh.predict(features)[0])
        peak_kw = float(rf_peak.predict(features)[0])

        total_kwh += kwh
        if peak_kw > max_peak_kw:
            max_peak_kw = peak_kw
            peak_timestamp = target_time

        load_category = "Peak" if peak_kw > 200 else ("Elevated" if peak_kw > 120 else "Nominal")

        forecast_points.append({
            "forecast_hour": step,
            "timestamp": target_time,
            "predicted_consumption_kwh": round(kwh, 2),
            "predicted_peak_load_kw": round(peak_kw, 2),
            "load_category": load_category,
        })

    grid_stress = max_peak_kw > 280

    return {
        "zone_id": zone_id,
        "zone_name": zone_name,
        "building_type": building_type_str,
        "forecast": forecast_points,
        "total_projected_kwh": round(total_kwh, 1),
        "peak_expected_kw": round(max_peak_kw, 1),
        "peak_time": peak_timestamp,
        "grid_stress_warning": grid_stress,
    }
