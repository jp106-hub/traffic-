import api from './api';
import { WaterRecord } from '../types';
import { WaterSummary } from '../types/api';

export const getWaterRecords = async (params?: { skip?: number; limit?: number; zone_id?: number }) => {
  const response = await api.get<WaterRecord[]>('/water', { params });
  return response.data;
};

export const getWaterSummary = async () => {
  const response = await api.get<WaterSummary>('/water/summary');
  return response.data;
};

export const createWaterRecord = async (data: Partial<WaterRecord>) => {
  const response = await api.post<WaterRecord>('/water', data);
  return response.data;
};
