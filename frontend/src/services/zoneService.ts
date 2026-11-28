import api from './api';
import { CityZone } from '../types';

export const getZones = async (params?: { skip?: number; limit?: number; is_active?: boolean }) => {
  const response = await api.get<CityZone[]>('/zones', { params });
  return response.data;
};

export const createZone = async (data: Partial<CityZone>) => {
  const response = await api.post<CityZone>('/zones', data);
  return response.data;
};
