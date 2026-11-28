import api from './api';
import { Report } from '../types';

export interface GenerateReportPayload {
  title?: string;
  report_type: string;
  format?: 'pdf' | 'csv' | 'json' | 'html';
  zone_id?: number;
  date_range?: string;
  parameters?: Record<string, any>;
}

export const getReports = async (params?: { skip?: number; limit?: number; report_type?: string }) => {
  const response = await api.get<Report[]>('/reports', { params });
  return response.data;
};

export const createReport = async (data: Partial<Report>) => {
  const response = await api.post<Report>('/reports/generate', data);
  return response.data;
};

export const generateReport = async (payload: GenerateReportPayload): Promise<Report> => {
  const response = await api.post<Report>('/reports/generate', payload);
  return response.data;
};

export const downloadReportFile = async (reportId: number, filename?: string) => {
  const response = await api.get(`/reports/${reportId}/download`, {
    responseType: 'blob',
  });
  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename || `report_${reportId}.dat`);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};
