import api from './api';
import { WeatherRecord } from '../types';

export const getWeatherRecords = async (params?: { skip?: number; limit?: number; zone_id?: number }) => {
  const response = await api.get<WeatherRecord[]>('/weather', { params });
  return response.data;
};

export const getCurrentWeather = async (zone_id?: number) => {
  const response = await api.get<WeatherRecord>('/weather/current', { params: { zone_id } });
  return response.data;
};

export const createWeatherRecord = async (data: Partial<WeatherRecord>) => {
  const response = await api.post<WeatherRecord>('/weather', data);
  return response.data;
};
