import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Tuple, Optional, List
from sqlalchemy.orm import Session
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.models.environment import PollutionRecord
from app.models.weather import WeatherRecord
from app.models.city import CityZone
from app.ml import SAVED_MODELS_DIR

MODEL_FILE = os.path.join(SAVED_MODELS_DIR, "air_quality_pipeline.joblib")


def get_aqi_category(aqi: float) -> Tuple[str, str]:
    if aqi <= 50:
        return "Good", "Air quality is satisfactory and poses little or no risk."
    elif aqi <= 100:
        return "Moderate", "Air quality is acceptable; sensitive groups should consider limiting prolonged outdoor exertion."
    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups", "General public not likely affected; active children and adults with respiratory disease should limit exertion."
    elif aqi <= 200:
        return "Unhealthy", "Everyone may begin to experience health effects; sensitive groups may experience more serious effects."
    elif aqi <= 300:
        return "Very Unhealthy", "Health alert: everyone may experience more serious health effects."
    else:
        return "Hazardous", "Health warnings of emergency conditions. The entire population is likely to be affected."


def train_air_quality_pipeline(db: Session) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    records = db.query(PollutionRecord).all()

    rows = []
    for r in records:
        ts = r.timestamp or datetime.now(timezone.utc)
        rows.append({
            "zone_id": r.zone_id,
            "hour": ts.hour,
            "day_of_week": ts.weekday(),
            "month": ts.month,
            "temperature": r.temperature if r.temperature is not None else 22.0,
            "humidity": r.humidity if r.humidity is not None else 55.0,
            "co2": r.co2 if r.co2 is not None else 415.0,
            "no2": r.no2 if r.no2 is not None else 25.0,
            "so2": r.so2 if r.so2 is not None else 8.0,
            "ozone": r.ozone if r.ozone is not None else 30.0,
            "aqi": r.aqi if r.aqi is not None else 65.0,
            "pm25": r.pm25 if r.pm25 is not None else 20.0,
            "pm10": r.pm10 if r.pm10 is not None else 35.0,
        })

    df = pd.DataFrame(rows)

    # Augment realistic distributions if data is small
    if len(df) < 100:
        zones = db.query(CityZone).all()
        zone_ids = [z.id for z in zones] or [1, 2, 3, 4, 5, 6, 7, 8]
        synth_rows = []
        for z_id in zone_ids:
            # Industrial has higher baseline
            base_aqi = 110 if z_id == 2 else (40 if z_id == 6 else 65)
            for d in range(14):
                for h in range(24):
                    temp = 18 + 10 * np.sin((h - 8) / 24 * 2 * np.pi) + np.random.normal(0, 2)
                    humidity = max(20, min(95, 65 - 15 * np.sin((h - 8) / 24 * 2 * np.pi) + np.random.normal(0, 5)))
                    rush_factor = 1.4 if (7 <= h <= 9 or 17 <= h <= 20) else 1.0

                    aqi_val = max(15, base_aqi * rush_factor + (temp - 20) * 0.8 + np.random.normal(0, 8))
                    pm25_val = max(3.0, aqi_val * 0.35 + np.random.normal(0, 3))
                    pm10_val = max(5.0, pm25_val * 1.6 + np.random.normal(0, 5))

                    synth_rows.append({
                        "zone_id": z_id,
                        "hour": h,
                        "day_of_week": d % 7,
                        "month": 11,
                        "temperature": round(temp, 1),
                        "humidity": round(humidity, 1),
                        "co2": round(410 + rush_factor * 20, 1),
                        "no2": round(20 + rush_factor * 15, 1),
                        "so2": round(8 + (10 if z_id == 2 else 0), 1),
                        "ozone": round(max(5, 25 + temp * 0.5), 1),
                        "aqi": round(aqi_val, 1),
                        "pm25": round(pm25_val, 1),
                        "pm10": round(pm10_val, 1),
                    })
        synth_df = pd.DataFrame(synth_rows)
        df = pd.concat([df, synth_df], ignore_index=True) if len(df) > 0 else synth_df

    feature_cols = ["zone_id", "hour", "day_of_week", "month", "temperature", "humidity"]
    X = df[feature_cols]
    y_aqi = df["aqi"]
    y_pm25 = df["pm25"]

    X_train, X_test, y_aqi_train, y_aqi_test, y_pm_train, y_pm_test = train_test_split(
        X, y_aqi, y_pm25, test_size=0.2, random_state=42
    )

    # Train Random Forest Regressors for AQI and PM2.5
    rf_aqi = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)
    rf_aqi.fit(X_train, y_aqi_train)
    aqi_preds = rf_aqi.predict(X_test)

    rf_pm25 = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)
    rf_pm25.fit(X_train, y_pm_train)
    pm25_preds = rf_pm25.predict(X_test)

    # Ridge baseline
    ridge_aqi = Ridge(alpha=1.0)
    ridge_aqi.fit(X_train, y_aqi_train)

    mae_aqi = float(mean_absolute_error(y_aqi_test, aqi_preds))
    rmse_aqi = float(np.sqrt(mean_squared_error(y_aqi_test, aqi_preds)))
    r2_aqi = float(r2_score(y_aqi_test, aqi_preds))

    mae_pm = float(mean_absolute_error(y_pm_test, pm25_preds))
    rmse_pm = float(np.sqrt(mean_squared_error(y_pm_test, pm25_preds)))
    r2_pm = float(r2_score(y_pm_test, pm25_preds))

    pipeline_artifact = {
        "rf_aqi": rf_aqi,
        "rf_pm25": rf_pm25,
        "ridge_aqi": ridge_aqi,
        "feature_cols": feature_cols,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "aqi": {"mae": round(mae_aqi, 2), "rmse": round(rmse_aqi, 2), "r2": round(r2_aqi, 4)},
            "pm25": {"mae": round(mae_pm, 2), "rmse": round(rmse_pm, 2), "r2": round(r2_pm, 4)},
        },
    }

    joblib.dump(pipeline_artifact, MODEL_FILE)

    summary_metrics = {
        "mae": round(mae_aqi, 2),
        "rmse": round(rmse_aqi, 2),
        "r2_score": round(r2_aqi, 4),
        "accuracy_score": round(max(0.0, min(1.0, r2_aqi)), 4),
        "dataset_size": len(df),
    }

    return pipeline_artifact, summary_metrics


def predict_air_quality(
    zone_id: int,
    hours_ahead: int = 24,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    if not os.path.exists(MODEL_FILE):
        if db:
            train_air_quality_pipeline(db)
        else:
            raise FileNotFoundError("Air quality model artifact not found. Please train first.")

    artifact = joblib.load(MODEL_FILE)
    rf_aqi = artifact["rf_aqi"]
    rf_pm25 = artifact["rf_pm25"]

    # Latest record for baseline
    current_aqi = None
    current_pm25 = None
    zone_name = f"Zone {zone_id}"
    if db:
        zone = db.query(CityZone).filter(CityZone.id == zone_id).first()
        if zone:
            zone_name = zone.name
        latest_rec = (
            db.query(PollutionRecord)
            .filter(PollutionRecord.zone_id == zone_id)
            .order_by(PollutionRecord.timestamp.desc())
            .first()
        )
        if latest_rec:
            current_aqi = latest_rec.aqi
            current_pm25 = latest_rec.pm25

    now = datetime.now(timezone.utc)
    forecast_points = []

    for h_step in range(1, hours_ahead + 1):
        target_time = now + timedelta(hours=h_step)
        h = target_time.hour
        dow = target_time.weekday()
        month = target_time.month

        # Estimated diurnal temperature & humidity curve
        temp_est = 20.0 + 8.0 * np.sin((h - 8) / 24.0 * 2 * np.pi)
        humid_est = 60.0 - 15.0 * np.sin((h - 8) / 24.0 * 2 * np.pi)

        features = pd.DataFrame([{
            "zone_id": zone_id,
            "hour": h,
            "day_of_week": dow,
            "month": month,
            "temperature": temp_est,
            "humidity": humid_est,
        }])

        pred_aqi = float(rf_aqi.predict(features)[0])
        pred_pm25 = float(rf_pm25.predict(features)[0])
        pred_pm10 = round(pred_pm25 * 1.6, 1)

        category, advisory = get_aqi_category(pred_aqi)

        forecast_points.append({
            "forecast_hour": h_step,
            "timestamp": target_time,
            "predicted_aqi": round(pred_aqi, 1),
            "predicted_pm25": round(pred_pm25, 1),
            "predicted_pm10": pred_pm10,
            "category": category,
            "health_advisory": advisory,
        })

    max_aqi = max(p["predicted_aqi"] for p in forecast_points) if forecast_points else 50
    risk_level = "High" if max_aqi > 150 else ("Moderate" if max_aqi > 100 else "Low")

    return {
        "zone_id": zone_id,
        "zone_name": zone_name,
        "current_aqi": current_aqi or (forecast_points[0]["predicted_aqi"] if forecast_points else 55.0),
        "current_pm25": current_pm25 or (forecast_points[0]["predicted_pm25"] if forecast_points else 18.0),
        "forecast": forecast_points,
        "dominant_pollutant": "PM2.5",
        "risk_level": risk_level,
    }
