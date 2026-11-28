import api from './api';
import { SystemSetting, AuditLog } from '../types';

export const getSettings = async () => {
  const response = await api.get<SystemSetting[]>('/admin/settings');
  return response.data;
};

export const updateSetting = async (key: string, value: string) => {
  const response = await api.put<SystemSetting>(`/admin/settings/${key}`, { value });
  return response.data;
};

export const getAuditLogs = async (params?: { skip?: number; limit?: number }) => {
  const response = await api.get<AuditLog[]>('/admin/audit-logs', { params });
  return response.data;
};
