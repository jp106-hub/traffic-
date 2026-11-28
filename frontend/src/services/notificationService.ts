import api from './api';
import { Notification } from '../types';

export const getNotifications = async (params?: { skip?: number; limit?: number; unread_only?: boolean; severity?: string; category?: string }) => {
  const response = await api.get<Notification[]>('/notifications', { params });
  return response.data;
};

export const markNotificationAsRead = async (id: number) => {
  const response = await api.patch<Notification>(`/notifications/${id}/read`);
  return response.data;
};

export const createNotification = async (data: Partial<Notification>) => {
  const response = await api.post<Notification>('/notifications', data);
  return response.data;
};

export const evaluateAlerts = async (): Promise<{ success: boolean; evaluated_at: string; new_alerts_count: number; alerts: any[] }> => {
  const response = await api.post('/notifications/evaluate');
  return response.data;
};
