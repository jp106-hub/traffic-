import api from './api';

export interface MLModelInfo {
  id: number;
  name: string;
  model_type: string;
  target_variable: string;
  algorithm: string;
  accuracy_score: number | null;
  mae: number | null;
  rmse: number | null;
  r2_score: number | null;
  model_path: string | null;
  is_active: boolean;
  trained_at: string | null;
  created_at: string | null;
  metrics_summary?: Record<string, any>;
}

export interface HotspotCluster {
  cluster_id: number;
  center_latitude: number;
  center_longitude: number;
  zone_id: number;
  zone_name: string;
  incident_count: number;
  risk_score: number;
  risk_level: string;
  primary_incident_type: string;
  severity_breakdown: Record<string, number>;
  radius_meters: number;
}

export interface TrafficForecastResult {
  zone_id: number;
  zone_name: string;
  target_timestamp: string;
  predicted_vehicle_count: number;
  predicted_congestion_level: string;
  confidence_score: number;
  factors: Record<string, any>;
  advisory: string;
}

export interface PollutionForecastResult {
  zone_id: number;
  zone_name: string;
  current_aqi: number;
  current_pm25: number;
  forecast: Array<{
    forecast_hour: number;
    timestamp: string;
    predicted_aqi: number;
    predicted_pm25: number;
    predicted_pm10: number;
    category: string;
    health_advisory: string;
  }>;
  dominant_pollutant: string;
  risk_level: string;
}

export interface ElectricityForecastResult {
  zone_id: number;
  zone_name: string;
  building_type: string;
  forecast: Array<{
    forecast_hour: number;
    timestamp: string;
    predicted_consumption_kwh: number;
    predicted_peak_load_kw: number;
    load_category: string;
  }>;
  total_projected_kwh: number;
  peak_expected_kw: number;
  peak_time: string | null;
  grid_stress_warning: boolean;
}

export interface WaterForecastResult {
  zone_id: number;
  zone_name: string;
  forecast: Array<{
    forecast_hour: number;
    timestamp: string;
    predicted_consumption_liters: number;
    anomaly_detected: boolean;
    anomaly_score: number;
    leak_probability_percent: number;
  }>;
  leakage_alert: boolean;
  anomaly_count: number;
  recommended_action: string;
}

export const predictionService = {
  getModels: async (): Promise<MLModelInfo[]> => {
    const res = await api.get<MLModelInfo[]>('/predictions/models');
    return res.data;
  },

  trainModel: async (target: string = 'all') => {
    const res = await api.post('/predictions/train', { target });
    return res.data;
  },

  predictTraffic: async (zone_id: number, weather_condition: string = 'Clear'): Promise<TrafficForecastResult> => {
    const res = await api.post<TrafficForecastResult>('/predictions/traffic', {
      zone_id,
      weather_condition,
    });
    return res.data;
  },

  predictPollution: async (zone_id: number, hours_ahead: number = 24): Promise<PollutionForecastResult> => {
    const res = await api.post<PollutionForecastResult>('/predictions/pollution', {
      zone_id,
      hours_ahead,
    });
    return res.data;
  },

  predictElectricity: async (zone_id: number, hours_ahead: number = 24): Promise<ElectricityForecastResult> => {
    const res = await api.post<ElectricityForecastResult>('/predictions/electricity', {
      zone_id,
      hours_ahead,
    });
    return res.data;
  },

  predictWater: async (zone_id: number, hours_ahead: number = 24): Promise<WaterForecastResult> => {
    const res = await api.post<WaterForecastResult>('/predictions/water', {
      zone_id,
      hours_ahead,
    });
    return res.data;
  },

  getHotspots: async (): Promise<HotspotCluster[]> => {
    const res = await api.get<HotspotCluster[]>('/predictions/hotspots');
    return res.data;
  },
};
