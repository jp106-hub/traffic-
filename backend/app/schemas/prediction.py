from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class MLModelResponse(BaseModel):
    id: int
    name: str
    model_type: Optional[str] = None
    target_variable: Optional[str] = None
    algorithm: Optional[str] = None
    accuracy_score: Optional[float] = None
    mae: Optional[float] = None
    rmse: Optional[float] = None
    r2_score: Optional[float] = None
    model_path: Optional[str] = None
    is_active: bool = True
    trained_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    metrics_summary: Optional[Dict[str, Any]] = None

    model_config = {"protected_namespaces": (), "from_attributes": True}


class TrainRequest(BaseModel):
    target: str = Field("all", description="Target model to train: 'all', 'traffic', 'air_quality', 'electricity', 'water', 'hotspots'")
    hyperparameters: Optional[Dict[str, Any]] = None


class TrainResponse(BaseModel):
    target: str
    status: str
    training_duration_seconds: float
    dataset_size: int
    models_trained: List[Dict[str, Any]]
    details: Optional[Dict[str, Any]] = None


class TrafficPredictRequest(BaseModel):
    zone_id: int
    timestamp: Optional[datetime] = None
    weather_condition: Optional[str] = "Clear"
    avg_speed: Optional[float] = None


class TrafficPredictResponse(BaseModel):
    zone_id: int
    zone_name: str
    target_timestamp: datetime
    predicted_vehicle_count: int
    predicted_congestion_level: str
    confidence_score: float
    factors: Dict[str, Any]
    advisory: str


class PollutionForecastPoint(BaseModel):
    forecast_hour: int
    timestamp: datetime
    predicted_aqi: float
    predicted_pm25: float
    predicted_pm10: Optional[float] = None
    category: str
    health_advisory: str


class PollutionPredictRequest(BaseModel):
    zone_id: int
    hours_ahead: int = Field(24, ge=1, le=72)


class PollutionPredictResponse(BaseModel):
    zone_id: int
    zone_name: str
    current_aqi: Optional[float] = None
    current_pm25: Optional[float] = None
    forecast: List[PollutionForecastPoint]
    dominant_pollutant: str
    risk_level: str


class ElectricityForecastPoint(BaseModel):
    forecast_hour: int
    timestamp: datetime
    predicted_consumption_kwh: float
    predicted_peak_load_kw: float
    load_category: str


class ElectricityPredictRequest(BaseModel):
    zone_id: int
    hours_ahead: int = Field(24, ge=1, le=72)
    ambient_temp_c: Optional[float] = None


class ElectricityPredictResponse(BaseModel):
    zone_id: int
    zone_name: str
    building_type: str
    forecast: List[ElectricityForecastPoint]
    total_projected_kwh: float
    peak_expected_kw: float
    peak_time: Optional[datetime] = None
    grid_stress_warning: bool


class WaterPredictRequest(BaseModel):
    zone_id: int
    hours_ahead: int = Field(24, ge=1, le=72)
    current_flow_liters: Optional[float] = None


class WaterForecastPoint(BaseModel):
    forecast_hour: int
    timestamp: datetime
    predicted_consumption_liters: float
    anomaly_detected: bool
    anomaly_score: float
    leak_probability_percent: float


class WaterPredictResponse(BaseModel):
    zone_id: int
    zone_name: str
    forecast: List[WaterForecastPoint]
    leakage_alert: bool
    anomaly_count: int
    recommended_action: str


class HotspotCluster(BaseModel):
    cluster_id: int
    center_latitude: float
    center_longitude: float
    zone_id: int
    zone_name: str
    incident_count: int
    risk_score: float  # 0 to 100
    risk_level: str    # Low, Medium, High, Critical
    primary_incident_type: str
    severity_breakdown: Dict[str, int]
    radius_meters: float
