import api from './api';
import { WasteRecord } from '../types';
import { WasteSummary } from '../types/api';

export const getWasteRecords = async (params?: { skip?: number; limit?: number; zone_id?: number }) => {
  const response = await api.get<WasteRecord[]>('/waste', { params });
  return response.data;
};

export const getWasteSummary = async () => {
  const response = await api.get<WasteSummary>('/waste/summary');
  return response.data;
};

export const createWasteRecord = async (data: Partial<WasteRecord>) => {
  const response = await api.post<WasteRecord>('/waste', data);
  return response.data;
};
