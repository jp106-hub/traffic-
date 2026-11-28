import api from './api';
import { TrafficRecord } from '../types';
import { TrafficSummary } from '../types/api';

export const getTrafficRecords = async (params?: { skip?: number; limit?: number; zone_id?: number; congestion_level?: string }) => {
  const response = await api.get<TrafficRecord[]>('/traffic', { params });
  return response.data;
};

export const getTrafficSummary = async (zone_id?: number) => {
  const response = await api.get<TrafficSummary>('/traffic/summary', { params: { zone_id } });
  return response.data;
};

export const createTrafficRecord = async (data: Partial<TrafficRecord>) => {
  const response = await api.post<TrafficRecord>('/traffic', data);
  return response.data;
};

export const deleteTrafficRecord = async (id: number) => {
  const response = await api.delete(`/traffic/${id}`);
  return response.data;
};
