import api from './api';
import { ElectricityRecord } from '../types';
import { ElectricitySummary } from '../types/api';

export const getElectricityRecords = async (params?: { skip?: number; limit?: number; zone_id?: number }) => {
  const response = await api.get<ElectricityRecord[]>('/electricity', { params });
  return response.data;
};

export const getElectricitySummary = async () => {
  const response = await api.get<ElectricitySummary>('/electricity/summary');
  return response.data;
};

export const createElectricityRecord = async (data: Partial<ElectricityRecord>) => {
  const response = await api.post<ElectricityRecord>('/electricity', data);
  return response.data;
};
