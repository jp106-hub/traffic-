import api from './api';
import { PollutionRecord } from '../types';
import { EnvironmentSummary } from '../types/api';

export const getPollutionRecords = async (params?: { skip?: number; limit?: number; zone_id?: number }) => {
  const response = await api.get<PollutionRecord[]>('/environment', { params });
  return response.data;
};

export const getEnvironmentSummary = async (zone_id?: number) => {
  const response = await api.get<EnvironmentSummary>('/environment/summary', { params: { zone_id } });
  return response.data;
};

export const createPollutionRecord = async (data: Partial<PollutionRecord>) => {
  const response = await api.post<PollutionRecord>('/environment', data);
  return response.data;
};
