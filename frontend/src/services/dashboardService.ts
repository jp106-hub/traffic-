import api from './api';
import { DashboardStats, DashboardSummary } from '../types/api';

export const getDashboardStats = async (): Promise<DashboardStats> => {
  const response = await api.get<DashboardStats>('/dashboard/stats');
  return response.data;
};

export const getDashboardSummary = async (): Promise<DashboardSummary> => {
  const response = await api.get<DashboardSummary>('/dashboard/summary');
  return response.data;
};
