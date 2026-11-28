import React, { useState, useEffect, useRef } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { Badge } from '../components/common/Badge';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import {
  MessageSquare,
  Send,
  Bot,
  User,
  Sparkles,
  AlertTriangle,
  ArrowRight,
  Plus,
  Trash2,
  Clock,
  Compass,
  CheckCircle2,
  ChevronRight,
  Database,
  Filter,
  Layers,
} from 'lucide-react';
import {
  aiService,
  AIConversation,
  AIMessage as APIMessage,
  CityInsight,
  AIChatResponse,
} from '../services/aiService';
import { getZones } from '../services/zoneService';
import { CityZone } from '../types';

interface DisplayMessage {
  id: string;
  sender: 'ai' | 'user';
  text: string;
  timestamp: string;
  intent?: string;
  sources?: string[];
  suggestedActions?: string[];
  suggestedFollowups?: string[];
}

export const AIAssistantPage: React.FC = () => {
  const [conversations, setConversations] = useState<AIConversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<number | null>(null);
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [input, setInput] = useState('');
  const [typing, setTyping] = useState(false);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [zoneFilter, setZoneFilter] = useState<number | undefined>(undefined);
  const [insights, setInsights] = useState<CityInsight[]>([]);
  const [showInsights, setShowInsights] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, typing]);

  const loadInitialData = async () => {
    try {
      const [convsData, zonesData, insightsData] = await Promise.all([
        aiService.getConversations(),
        getZones(),
        aiService.getInsights(),
      ]);
      setConversations(convsData);
      setZones(zonesData);
      setInsights(insightsData);

      if (convsData.length > 0) {
        loadConversation(convsData[0].id);
      } else {
        startNewConversation();
      }
    } catch (err) {
      console.error('Failed to load initial AI assistant data:', err);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadConversation = async (convId: number) => {
    try {
      setActiveConvId(convId);
      const detail = await aiService.getConversationDetail(convId);
      const formatted: DisplayMessage[] = detail.messages.map((m) => {
        let meta: any = {};
        if (m.metadata_json) {
          try {
            meta = JSON.parse(m.metadata_json);
          } catch (e) {
            meta = {};
          }
        }
        return {
          id: m.id.toString(),
          sender: m.role === 'assistant' ? 'ai' : 'user',
          text: m.content,
          timestamp: new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          intent: meta.intent,
          sources: meta.sources,
          suggestedActions: meta.suggested_actions,
          suggestedFollowups: meta.suggested_followups,
        };
      });

      if (formatted.length === 0) {
        setMessages([
          {
            id: 'welcome',
            sender: 'ai',
            text: 'Greetings Commander. I am your Smart City AI Assistant connected to live telemetry, municipal GIS, and predictive ML models. How may I assist your operations today?',
            timestamp: 'Just now',
          },
        ]);
      } else {
        setMessages(formatted);
      }
    } catch (err) {
      console.error('Failed to load conversation details:', err);
    }
  };

  const startNewConversation = async () => {
    try {
      const newConv = await aiService.createConversation('New Operations Inquiry');
      setConversations((prev) => [newConv, ...prev]);
      setActiveConvId(newConv.id);
      setMessages([
        {
          id: 'welcome',
          sender: 'ai',
          text: 'Greetings Commander. I am your Smart City AI Assistant connected to live telemetry, municipal GIS, and predictive ML models. How may I assist your operations today?',
          timestamp: 'Just now',
        },
      ]);
    } catch (err) {
      console.error('Failed to create new conversation:', err);
    }
  };

  const handleDeleteConversation = async (e: React.MouseEvent, convId: number) => {
    e.stopPropagation();
    try {
      await aiService.deleteConversation(convId);
      setConversations((prev) => prev.filter((c) => c.id !== convId));
      if (activeConvId === convId) {
        const remaining = conversations.filter((c) => c.id !== convId);
        if (remaining.length > 0) {
          loadConversation(remaining[0].id);
        } else {
          startNewConversation();
        }
      }
    } catch (err) {
      console.error('Failed to delete conversation:', err);
    }
  };

  const handleSend = async (textToSend?: string) => {
    const query = textToSend || input;
    if (!query.trim()) return;

    const userMsg: DisplayMessage = {
      id: Date.now().toString(),
      sender: 'user',
      text: query,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setTyping(true);

    try {
      const resp: AIChatResponse = await aiService.chat(query, activeConvId || undefined, zoneFilter);

      // Update active conversation ID if newly created
      if (!activeConvId || activeConvId !== resp.conversation_id) {
        setActiveConvId(resp.conversation_id);
      }

      // Refresh conversations list to update titles/timestamps
      const updatedList = await aiService.getConversations();
      setConversations(updatedList);

      const aiMsg: DisplayMessage = {
        id: resp.assistant_message_id.toString(),
        sender: 'ai',
        text: resp.reply,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        intent: resp.query_intent,
        sources: resp.data_sources_used,
        suggestedActions: resp.suggested_actions,
        suggestedFollowups: resp.suggested_followups,
      };

      setMessages((prev) => [...prev, aiMsg]);
    } catch (err) {
      console.error('AI chat failed:', err);
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          sender: 'ai',
          text: '⚠️ Communication timeout with telemetry query engine. Please check backend API status.',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    } finally {
      setTyping(false);
    }
  };

  const suggestedPills = [
    'Check Downtown AQI',
    'Which zones have heavy traffic?',
    'Show accident hotspots',
    'Energy Peak Forecast for Zone 1',
    'Water Leakage Risks',
    'Compare Downtown and Industrial District',
  ];

  // Helper to render markdown content with tables, bold, and bullet points
  const renderFormattedMarkdown = (text: string) => {
    const lines = text.split('\n');
    const elements: React.ReactNode[] = [];
    let tableRows: string[][] = [];
    let isTable = false;

    const flushTable = (keyIdx: number) => {
      if (tableRows.length > 0) {
        const headers = tableRows[0];
        const body = tableRows.slice(1).filter((r) => !r.every((cell) => cell.includes('---')));
        elements.push(
          <div key={`tbl-${keyIdx}`} className="my-3 overflow-x-auto rounded-xl border border-gray-800 bg-gray-950/70 p-2">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-gray-800 text-purple-300">
                  {headers.map((h, i) => (
                    <th key={i} className="p-2 font-semibold">
                      {renderInlineFormatting(h.trim())}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800/40">
                {body.map((row, rIdx) => (
                  <tr key={rIdx} className="hover:bg-gray-800/20">
                    {row.map((cell, cIdx) => (
                      <td key={cIdx} className="p-2 text-gray-200">
                        {renderInlineFormatting(cell.trim())}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
        tableRows = [];
      }
      isTable = false;
    };

    const renderInlineFormatting = (str: string) => {
      // Parse bold **text**
      const parts = str.split(/(\*\*.*?\*\*)/g);
      return parts.map((part, i) => {
        if (part.startsWith('**') && part.endsWith('**')) {
          return <strong key={i} className="font-bold text-white">{part.slice(2, -2)}</strong>;
        }
        return part;
      });
    };

    lines.forEach((line, idx) => {
      const trimmed = line.trim();
      if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
        isTable = true;
        const cells = trimmed
          .slice(1, -1)
          .split('|')
          .map((c) => c.trim());
        tableRows.push(cells);
        return;
      }

      if (isTable) {
        flushTable(idx);
      }

      if (trimmed.startsWith('### ')) {
        elements.push(
          <h4 key={idx} className="text-sm font-bold text-purple-300 mt-2 mb-1 flex items-center gap-1.5">
            {renderInlineFormatting(trimmed.slice(4))}
          </h4>
        );
      } else if (trimmed.startsWith('#### ')) {
        elements.push(
          <h5 key={idx} className="text-xs font-semibold text-gray-200 mt-2 mb-1">
            {renderInlineFormatting(trimmed.slice(5))}
          </h5>
        );
      } else if (trimmed.startsWith('- ')) {
        elements.push(
          <li key={idx} className="ml-4 list-disc text-xs text-gray-300 leading-relaxed my-0.5">
            {renderInlineFormatting(trimmed.slice(2))}
          </li>
        );
      } else if (trimmed.length > 0) {
        elements.push(
          <p key={idx} className="text-xs text-gray-300 leading-relaxed my-1">
            {renderInlineFormatting(trimmed)}
          </p>
        );
      }
    });

    if (isTable) {
      flushTable(lines.length);
    }

    return <div className="space-y-1">{elements}</div>;
  };

  return (
    <div className="flex flex-col h-[calc(100vh-7.5rem)] space-y-3">
      <PageHeader
        title="Municipal Autonomous AI Operations Assistant"
        description="Data-grounded real-time assistant executing safe ORM telemetry queries and RAG intelligence"
        actions={
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowInsights(!showInsights)}
              className={`flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition-all ${
                showInsights
                  ? 'border-amber-700 bg-amber-950/60 text-amber-200'
                  : 'border-gray-800 bg-gray-900/80 text-gray-300 hover:bg-gray-800'
              }`}
            >
              <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
              Proactive Insights ({insights.length})
            </button>
            <button
              onClick={startNewConversation}
              className="flex items-center gap-1.5 rounded-xl border border-purple-800 bg-purple-950/70 px-3 py-1.5 text-xs font-semibold text-purple-200 hover:bg-purple-900"
            >
              <Plus className="h-3.5 w-3.5" />
              New Session
            </button>
          </div>
        }
      />

      {/* Proactive Insights Collapsible Drawer */}
      {showInsights && (
        <div className="rounded-2xl border border-amber-900/60 bg-amber-950/20 p-4 backdrop-blur-sm animate-fadeIn space-y-3">
          <div className="flex items-center justify-between border-b border-amber-900/40 pb-2">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-amber-400" />
              <h3 className="text-xs font-bold text-amber-200 uppercase tracking-wider">
                Autonomous Proactive City Alerts
              </h3>
            </div>
            <span className="text-[11px] text-gray-400">Live Telemetry Triggers</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {insights.map((ins) => (
              <div
                key={ins.id}
                onClick={() => handleSend(`Investigate: ${ins.title}`)}
                className="cursor-pointer rounded-xl border border-gray-800/80 bg-gray-900/80 p-3 hover:border-amber-500/50 transition-all text-xs space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <Badge variant={ins.severity === 'critical' ? 'red' : 'amber'}>
                    {ins.severity.toUpperCase()}
                  </Badge>
                  <span className="text-[10px] text-gray-500">{ins.zone_name}</span>
                </div>
                <h4 className="font-bold text-white text-[11px] leading-snug">{ins.title}</h4>
                <p className="text-[11px] text-gray-400 line-clamp-2">{ins.summary}</p>
                <div className="flex items-center gap-1 text-[10px] text-purple-400 font-medium pt-1">
                  <span>Ask Assistant</span>
                  <ChevronRight className="h-3 w-3" />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Container: Sidebar + Chat Feed */}
      <div className="flex-1 flex gap-4 overflow-hidden rounded-2xl border border-gray-800 bg-gray-900/60 backdrop-blur-sm">
        {/* Conversations History Sidebar */}
        {sidebarOpen && (
          <div className="w-64 border-r border-gray-800 bg-gray-950/60 flex flex-col justify-between hidden md:flex shrink-0">
            <div className="p-3 border-b border-gray-800 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <MessageSquare className="h-4 w-4 text-purple-400" />
                <span className="text-xs font-bold text-white uppercase tracking-wider">Sessions</span>
              </div>
              <button
                onClick={startNewConversation}
                className="rounded-lg bg-gray-800 p-1 text-gray-300 hover:text-white"
                title="Start new conversation"
              >
                <Plus className="h-3.5 w-3.5" />
              </button>
            </div>

            {/* Conversation List */}
            <div className="flex-1 overflow-y-auto p-2 space-y-1">
              {conversations.map((c) => (
                <div
                  key={c.id}
                  onClick={() => loadConversation(c.id)}
                  className={`group flex items-center justify-between rounded-xl px-2.5 py-2 text-xs cursor-pointer transition-all ${
                    activeConvId === c.id
                      ? 'bg-purple-950/40 text-purple-200 border border-purple-800/60 font-semibold'
                      : 'text-gray-400 hover:bg-gray-900 hover:text-gray-200'
                  }`}
                >
                  <div className="flex items-center gap-2 truncate">
                    <Compass className="h-3.5 w-3.5 shrink-0 text-gray-500" />
                    <span className="truncate">{c.title || `Session #${c.id}`}</span>
                  </div>
                  <button
                    onClick={(e) => handleDeleteConversation(e, c.id)}
                    className="opacity-0 group-hover:opacity-100 p-1 text-gray-500 hover:text-red-400 transition-opacity"
                    title="Delete session"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              ))}
            </div>

            <div className="p-3 border-t border-gray-800 text-[11px] text-gray-500 flex items-center gap-2">
              <Database className="h-3.5 w-3.5 text-green-500" />
              <span>Grounded in SCIS ORM Data</span>
            </div>
          </div>
        )}

        {/* Chat Conversation Feed */}
        <div className="flex-1 flex flex-col justify-between overflow-hidden p-4">
          {/* Quick Preset Pills */}
          <div className="flex items-center gap-2 overflow-x-auto pb-2 border-b border-gray-800/60 text-xs no-scrollbar">
            <span className="text-[11px] text-gray-500 shrink-0 font-medium">Quick Telemetry:</span>
            {suggestedPills.map((pill, idx) => (
              <button
                key={idx}
                onClick={() => handleSend(pill)}
                className="shrink-0 rounded-full border border-gray-800 bg-gray-900/90 px-3 py-1 text-[11px] text-gray-300 hover:border-purple-600 hover:text-white transition-all shadow-sm"
              >
                {pill}
              </button>
            ))}
          </div>

          {/* Messages Scroll Area */}
          <div className="flex-1 overflow-y-auto space-y-4 py-4 pr-2">
            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex items-start gap-3 ${
                  m.sender === 'user' ? 'flex-row-reverse' : ''
                }`}
              >
                <div
                  className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl shadow-md ${
                    m.sender === 'ai'
                      ? 'bg-gradient-to-tr from-purple-700 to-blue-600 text-white shadow-purple-500/20'
                      : 'bg-gray-800 text-gray-300 border border-gray-700'
                  }`}
                >
                  {m.sender === 'ai' ? <Bot className="h-4 w-4" /> : <User className="h-4 w-4" />}
                </div>

                <div
                  className={`flex max-w-[85%] flex-col space-y-1.5 ${
                    m.sender === 'user' ? 'items-end' : 'items-start'
                  }`}
                >
                  {/* Message Bubble */}
                  <div
                    className={`rounded-2xl p-4 text-xs shadow-sm ${
                      m.sender === 'user'
                        ? 'bg-purple-600 text-white font-medium rounded-tr-none'
                        : 'border border-gray-800/80 bg-gray-900/90 text-gray-200 rounded-tl-none'
                    }`}
                  >
                    {m.sender === 'ai' ? (
                      renderFormattedMarkdown(m.text)
                    ) : (
                      <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
                    )}

                    {/* Telemetry Sources Badge Row */}
                    {m.sender === 'ai' && m.sources && m.sources.length > 0 && (
                      <div className="mt-3 pt-2.5 border-t border-gray-800/80 flex flex-wrap items-center gap-1.5 text-[10px] text-gray-400">
                        <span className="font-semibold text-gray-500">Verified Sources:</span>
                        {m.sources.map((s, idx) => (
                          <span
                            key={idx}
                            className="rounded-md bg-gray-950 px-2 py-0.5 border border-gray-800 font-mono text-purple-300"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    )}

                    {/* Operational Recommendations */}
                    {m.sender === 'ai' && m.suggestedActions && m.suggestedActions.length > 0 && (
                      <div className="mt-3 pt-2 border-t border-gray-800/80">
                        <span className="text-[10px] font-bold text-green-400 uppercase tracking-wider block mb-1">
                          Operational Action Directives:
                        </span>
                        <div className="space-y-1">
                          {m.suggestedActions.map((act, idx) => (
                            <div key={idx} className="flex items-center gap-1.5 text-[11px] text-gray-300">
                              <CheckCircle2 className="h-3 w-3 text-green-400 shrink-0" />
                              <span>{act}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Follow-up Prompts Chips */}
                  {m.sender === 'ai' && m.suggestedFollowups && m.suggestedFollowups.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                      <span className="text-[10px] text-gray-500">Suggested Follow-ups:</span>
                      {m.suggestedFollowups.map((f, idx) => (
                        <button
                          key={idx}
                          onClick={() => handleSend(f)}
                          className="rounded-lg border border-purple-900/60 bg-purple-950/20 px-2.5 py-1 text-[10px] text-purple-300 hover:bg-purple-900/40 transition-all flex items-center gap-1"
                        >
                          <span>{f}</span>
                          <ArrowRight className="h-2.5 w-2.5" />
                        </button>
                      ))}
                    </div>
                  )}

                  <span className="text-[10px] text-gray-500 px-1">{m.timestamp}</span>
                </div>
              </div>
            ))}

            {typing && (
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-purple-600 text-white shadow-md shadow-purple-500/20">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="flex items-center gap-2 rounded-2xl rounded-tl-none border border-gray-800 bg-gray-900/90 px-4 py-3 text-xs text-purple-300">
                  <LoadingSpinner size="sm" />
                  <span>Querying municipal database & executing neural models...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Chat Input Box */}
          <div className="border-t border-gray-800/80 pt-3 space-y-2">
            <div className="flex items-center justify-between text-[11px] text-gray-400">
              <div className="flex items-center gap-2">
                <Filter className="h-3 w-3 text-purple-400" />
                <span>Sector Filter:</span>
                <select
                  value={zoneFilter || ''}
                  onChange={(e) => setZoneFilter(e.target.value ? Number(e.target.value) : undefined)}
                  className="rounded-lg border border-gray-800 bg-gray-950 px-2 py-0.5 text-[11px] text-gray-300 focus:outline-none"
                >
                  <option value="">Auto-Detect from Query</option>
                  {zones.map((z) => (
                    <option key={z.id} value={z.id}>
                      {z.name}
                    </option>
                  ))}
                </select>
              </div>
              <span className="text-gray-500">Press Enter to Send</span>
            </div>

            <div className="flex items-center gap-2 rounded-2xl border border-gray-800 bg-gray-950 px-3 py-1.5 focus-within:border-purple-600 focus-within:ring-1 focus-within:ring-purple-600 transition-all">
              <input
                type="text"
                placeholder="Ask city intelligence (e.g. 'What is the current AQI in Downtown?', 'Predict electricity for Zone 1')..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                disabled={typing}
                className="flex-1 bg-transparent py-2 text-xs text-white placeholder-gray-500 focus:outline-none"
              />
              <button
                onClick={() => handleSend()}
                disabled={!input.trim() || typing}
                className="flex h-8 w-8 items-center justify-center rounded-xl bg-purple-600 text-white shadow-md shadow-purple-500/25 transition-all hover:bg-purple-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Send className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
