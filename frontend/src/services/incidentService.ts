import api from './api';
import { EmergencyIncident } from '../types';
import { IncidentSummary } from '../types/api';

export const getIncidents = async (params?: { skip?: number; limit?: number; status?: string; severity?: string; zone_id?: number }) => {
  const response = await api.get<EmergencyIncident[]>('/incidents', { params });
  return response.data;
};

export const getIncidentSummary = async () => {
  const response = await api.get<IncidentSummary>('/incidents/summary');
  return response.data;
};

export const createIncident = async (data: Partial<EmergencyIncident>) => {
  const response = await api.post<EmergencyIncident>('/incidents', data);
  return response.data;
};

export const updateIncident = async (id: number, data: Partial<EmergencyIncident>) => {
  const response = await api.put<EmergencyIncident>(`/incidents/${id}`, data);
  return response.data;
};

export const deleteIncident = async (id: number) => {
  const response = await api.delete(`/incidents/${id}`);
  return response.data;
};
