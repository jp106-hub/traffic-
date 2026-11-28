import api from './api';
import { LoginResponse } from '../types/api';
import { User } from '../types';

export const login = async (credentials: { email: string; password: string }): Promise<LoginResponse> => {
  const response = await api.post<LoginResponse>('/auth/login', credentials);
  return response.data;
};

export const register = async (userData: { email: string; username: string; password: string; full_name?: string }): Promise<User> => {
  const response = await api.post<User>('/auth/register', userData);
  return response.data;
};

export const getMe = async (): Promise<User> => {
  const response = await api.get<User>('/auth/me');
  return response.data;
};

export const refreshToken = async (): Promise<LoginResponse> => {
  const response = await api.post<LoginResponse>('/auth/refresh');
  return response.data;
};
