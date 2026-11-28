import api from './api';
import { SensorDevice, SensorReading } from '../types';

export interface SimulatorStatus {
  is_running: boolean;
  interval_seconds: number;
  readings_generated: number;
  ticks_count: number;
  last_tick_at: string | null;
}

export const getSensors = async (params?: { skip?: number; limit?: number; status?: string; sensor_type?: string }) => {
  const response = await api.get<SensorDevice[]>('/sensors', { params });
  return response.data;
};

export const createSensor = async (data: Partial<SensorDevice>) => {
  const response = await api.post<SensorDevice>('/sensors', data);
  return response.data;
};

export const getSensorReadings = async (params?: { skip?: number; limit?: number; device_id?: string }) => {
  const response = await api.get<SensorReading[]>('/sensors/readings', { params });
  return response.data;
};

export const createSensorReading = async (data: Partial<SensorReading>) => {
  const response = await api.post<SensorReading>('/sensors/readings', data);
  return response.data;
};

export const getSimulatorStatus = async (): Promise<SimulatorStatus> => {
  const response = await api.get<SimulatorStatus>('/sensors/simulator/status');
  return response.data;
};

export const startSimulator = async (intervalSeconds: number = 10): Promise<{ message: string; status: SimulatorStatus }> => {
  const response = await api.post('/sensors/simulator/start', { interval_seconds: intervalSeconds });
  return response.data;
};

export const stopSimulator = async (): Promise<{ message: string; status: SimulatorStatus }> => {
  const response = await api.post('/sensors/simulator/stop');
  return response.data;
};

export const tickSimulator = async (): Promise<any> => {
  const response = await api.post('/sensors/simulator/tick');
  return response.data;
};

export const ingestSensorReading = async (
  sensorId: number,
  data: { reading_type: string; value: number; unit?: string; is_simulated?: boolean }
) => {
  const response = await api.post(`/sensors/${sensorId}/reading`, data);
  return response.data;
};
