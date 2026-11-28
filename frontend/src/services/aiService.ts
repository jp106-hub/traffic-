import api from './api';

export interface AIMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  metadata_json?: string;
  created_at: string;
}

export interface AIConversation {
  id: number;
  user_id: number;
  title: string;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface AIChatResponse {
  conversation_id: number;
  user_message_id: number;
  assistant_message_id: number;
  reply: string;
  query_intent: string;
  data_sources_used: string[];
  structured_data?: Record<string, any>;
  suggested_actions: string[];
  suggested_followups: string[];
}

export interface CityInsight {
  id: string;
  type: string;
  severity: 'info' | 'warning' | 'critical';
  title: string;
  summary: string;
  zone_id?: number;
  zone_name?: string;
  metric_value?: string;
  recommendation: string;
  timestamp: string;
}

export const aiService = {
  chat: async (prompt: string, conversation_id?: number, zone_filter?: number): Promise<AIChatResponse> => {
    const res = await api.post<AIChatResponse>('/ai/chat', {
      prompt,
      conversation_id,
      zone_filter,
    });
    return res.data;
  },

  getConversations: async (skip: number = 0, limit: number = 30): Promise<AIConversation[]> => {
    const res = await api.get<AIConversation[]>('/ai/conversations', {
      params: { skip, limit },
    });
    return res.data;
  },

  getConversationDetail: async (id: number): Promise<{ conversation: AIConversation; messages: AIMessage[] }> => {
    const res = await api.get(`/ai/conversations/${id}`);
    return res.data;
  },

  createConversation: async (title?: string): Promise<AIConversation> => {
    const res = await api.post<AIConversation>('/ai/conversations', { title });
    return res.data;
  },

  deleteConversation: async (id: number): Promise<void> => {
    await api.delete(`/ai/conversations/${id}`);
  },

  getInsights: async (): Promise<CityInsight[]> => {
    const res = await api.get<CityInsight[]>('/ai/insights');
    return res.data;
  },
};
