// API Response & Request Types
import { User, EmergencyIncident, CityZone } from './index';

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface DashboardStats {
  total_zones: number;
  total_sensors: number;
  active_sensors: number;
  total_traffic_records: number;
  avg_aqi?: number | null;
  total_pollution_records: number;
  total_weather_records: number;
  active_incidents: number;
  total_incidents: number;
  total_electricity_records: number;
  total_water_records: number;
  total_waste_records: number;
  total_complaints: number;
  total_notifications: number;
  total_users: number;
  avg_traffic_speed?: number | null;
  total_electricity_consumption?: number | null;
  total_water_consumption?: number | null;
}

export interface DashboardSummary {
  stats: DashboardStats;
  recent_incidents: EmergencyIncident[];
  zone_summary: CityZone[];
}

export interface TrafficSummary {
  total_records: number;
  avg_vehicle_count?: number | null;
  avg_speed?: number | null;
  congestion_distribution: Record<string, number>;
}

export interface EnvironmentSummary {
  avg_aqi?: number | null;
  category_distribution: Record<string, number>;
  latest_record?: any;
}

export interface ElectricitySummary {
  total_consumption?: number | null;
  avg_consumption?: number | null;
  peak_demand?: number | null;
  grid_status_counts: Record<string, number>;
}

export interface WaterSummary {
  total_consumption?: number | null;
  avg_reservoir_pct?: number | null;
  contamination_alerts: number;
}

export interface WasteSummary {
  total_records: number;
  avg_fill_level?: number | null;
  overfilled_bins: number;
  type_distribution: Record<string, number>;
}

export interface IncidentSummary {
  total_incidents: number;
  active_incidents: number;
  severity_distribution: Record<string, number>;
  status_distribution: Record<string, number>;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface ApiError {
  detail: string;
  status?: number;
}
