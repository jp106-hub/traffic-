// Common Types and Domain Models

export interface User {
  id: number;
  email: string;
  username: string;
  full_name?: string;
  is_active: boolean;
  is_superadmin: boolean;
  created_at?: string;
  roles: string[];
}

export interface CityZone {
  id: number;
  name: string;
  code: string;
  description?: string;
  latitude: number;
  longitude: number;
  area_sq_km?: number;
  population?: number;
  zone_type?: string; // residential, commercial, industrial, mixed
  is_active: boolean;
}

export interface SensorDevice {
  id: number;
  device_id: string;
  name: string;
  sensor_type: string; // traffic_camera, aqi_monitor, weather_station, flood_sensor, energy_meter, waste_level
  status: 'online' | 'offline' | 'maintenance' | 'fault' | 'active' | 'inactive';
  zone_id?: number;
  latitude?: number;
  longitude?: number;
  battery_level?: number;
  last_ping?: string;
  installation_date?: string;
}

export interface SensorReading {
  id: number;
  device_id: string;
  sensor_type: string;
  value: number;
  unit: string;
  status: string;
  timestamp: string;
}

export interface TrafficRecord {
  id: number;
  zone_id: number;
  intersection_name?: string;
  vehicle_count: number;
  avg_speed: number;
  congestion_level: 'low' | 'moderate' | 'high' | 'severe';
  incident_reported: boolean;
  timestamp: string;
  zone?: CityZone;
}

export interface PollutionRecord {
  id: number;
  zone_id: number;
  aqi: number;
  pm25?: number;
  pm10?: number;
  co?: number;
  no2?: number;
  so2?: number;
  o3?: number;
  air_quality_category: 'Good' | 'Moderate' | 'Unhealthy for Sensitive Groups' | 'Unhealthy' | 'Very Unhealthy' | 'Hazardous';
  timestamp: string;
  zone?: CityZone;
}

export interface WeatherRecord {
  id: number;
  zone_id: number;
  temperature: number;
  humidity: number;
  wind_speed: number;
  rainfall: number;
  condition: string;
  air_pressure?: number;
  uv_index?: number;
  timestamp: string;
  zone?: CityZone;
}

export interface EmergencyIncident {
  id: number;
  title: string;
  description?: string;
  incident_type: 'fire' | 'accident' | 'flood' | 'medical' | 'hazard' | 'crime' | 'other';
  severity: 'low' | 'medium' | 'high' | 'critical';
  status: 'reported' | 'dispatched' | 'on_scene' | 'resolved' | 'closed';
  zone_id: number;
  latitude?: number;
  longitude?: number;
  reported_at: string;
  resolved_at?: string;
  units_dispatched?: number;
  zone?: CityZone;
}

export interface ElectricityRecord {
  id: number;
  zone_id: number;
  consumption_kwh: number;
  peak_load_kw?: number;
  peak_demand_kw?: number;
  building_type?: string;
  meter_id?: string;
  cost?: number;
  grid_status?: 'stable' | 'stressed' | 'critical' | 'blackout';
  renewable_percentage?: number;
  is_simulated?: boolean;
  timestamp: string;
  zone?: CityZone;
}

export interface WaterRecord {
  id: number;
  zone_id: number;
  consumption_liters: number;
  reservoir_level_pct: number;
  water_pressure_bar?: number;
  quality_ph?: number;
  contamination_alert: boolean;
  timestamp: string;
  zone?: CityZone;
}

export interface WasteRecord {
  id: number;
  zone_id: number;
  bin_id?: string;
  waste_type: 'general' | 'recyclable' | 'organic' | 'hazardous';
  fill_level_pct: number;
  collected: boolean;
  collection_time?: string;
  weight_kg?: number;
  timestamp: string;
  zone?: CityZone;
}

export interface Notification {
  id: number;
  title: string;
  message: string;
  type: 'info' | 'warning' | 'alert' | 'emergency';
  is_read: boolean;
  created_at: string;
  user_id?: number;
  action_url?: string;
}

export interface Complaint {
  id: number;
  title: string;
  description: string;
  category: string;
  status: 'pending' | 'in_progress' | 'resolved' | 'rejected';
  zone_id?: number;
  created_at: string;
}

export interface MLModel {
  id: number;
  name: string;
  task_type: string;
  accuracy?: number;
  status: 'active' | 'training' | 'deprecated';
  last_trained?: string;
}

export interface MLPrediction {
  id: number;
  model_id: number;
  zone_id?: number;
  predicted_metric: string;
  predicted_value: number;
  confidence_score?: number;
  prediction_target_time: string;
  created_at: string;
}

export interface Report {
  id: number;
  title: string;
  report_type: string;
  format: string;
  generated_by?: string;
  status: string;
  download_url?: string;
  file_path?: string;
  parameters?: any;
  created_at: string;
}

export interface SystemSetting {
  id: number;
  key: string;
  value: string;
  description?: string;
  updated_at?: string;
}

export interface AuditLog {
  id: number;
  user_id?: number;
  username?: string;
  action: string;
  resource: string;
  details?: string;
  ip_address?: string;
  timestamp: string;
}
