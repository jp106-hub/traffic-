import api from './api';
import { User } from '../types';

export const getUsers = async (params?: { skip?: number; limit?: number }) => {
  const response = await api.get<User[]>('/users', { params });
  return response.data;
};

export const createUser = async (data: any) => {
  const response = await api.post<User>('/users', data);
  return response.data;
};

export const updateUser = async (id: number, data: any) => {
  const response = await api.put<User>(`/users/${id}`, data);
  return response.data;
};

export const deleteUser = async (id: number) => {
  const response = await api.delete(`/users/${id}`);
  return response.data;
};
