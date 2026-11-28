from pydantic import BaseModel
from typing import Optional, Dict, Any


class DashboardStats(BaseModel):
    total_zones: int = 0
    total_sensors: int = 0
    active_sensors: int = 0
    total_traffic_records: int = 0
    avg_aqi: Optional[float] = None
    total_pollution_records: int = 0
    total_weather_records: int = 0
    active_incidents: int = 0
    total_incidents: int = 0
    total_electricity_records: int = 0
    total_water_records: int = 0
    total_waste_records: int = 0
    total_complaints: int = 0
    total_notifications: int = 0
    total_users: int = 0
    avg_traffic_speed: Optional[float] = None
    total_electricity_consumption: Optional[float] = None
    total_water_consumption: Optional[float] = None


class DashboardSummary(BaseModel):
    stats: DashboardStats
    recent_incidents: list = []
    zone_summary: list = []
