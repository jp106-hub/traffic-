import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { Badge } from '../components/common/Badge';
import {
  Bell,
  CheckCheck,
  RefreshCw,
  AlertCircle,
  Info,
  ShieldAlert,
  Check,
  Zap,
  Activity,
} from 'lucide-react';
import {
  getNotifications,
  markNotificationAsRead,
  evaluateAlerts,
} from '../services/notificationService';
import { Notification } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const NotificationsPage: React.FC = () => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [severityFilter, setSeverityFilter] = useState('all');

  const loadData = async () => {
    setLoading(true);
    try {
      const data = await getNotifications().catch(() => []);
      setNotifications(data || []);
    } catch {
      toast.error('Failed to load notifications');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleScanAlerts = async () => {
    setScanning(true);
    try {
      const res = await evaluateAlerts();
      toast.success(
        res.new_alerts_count > 0
          ? `Discovered ${res.new_alerts_count} new infrastructure alert(s)!`
          : 'Telemetry scan complete. No new threshold anomalies found.'
      );
      loadData();
    } catch {
      toast.error('Alert engine scan failed');
    } finally {
      setScanning(false);
    }
  };

  const handleMarkAsRead = async (id: number) => {
    try {
      await markNotificationAsRead(id);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
      toast.success('Marked as read');
    } catch {
      toast.error('Failed to update status');
    }
  };

  const handleMarkAll = async () => {
    const unread = notifications.filter((n) => !n.is_read);
    await Promise.all(unread.map((n) => markNotificationAsRead(n.id).catch(() => {})));
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    toast.success('All notifications marked as read');
  };

  const filtered = notifications.filter((n) => {
    if (severityFilter === 'all') return true;
    if (severityFilter === 'unread') return !n.is_read;
    const sev = ((n as any).severity || n.type || '').toLowerCase();
    return sev === severityFilter;
  });

  const getSeverityBadgeVariant = (severityOrType?: string) => {
    const s = (severityOrType || 'info').toLowerCase();
    if (s === 'critical' || s === 'emergency') return 'red';
    if (s === 'high' || s === 'alert') return 'amber';
    if (s === 'medium') return 'amber';
    return 'blue';
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Municipal Broadcasts & Notification Feed"
        description="High-priority infrastructure alerts, sensor threshold alarms, and dispatch status bulletins"
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={handleScanAlerts}
              disabled={scanning}
              className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-rose-600 to-amber-600 px-3.5 py-2 text-xs font-bold text-white shadow-lg shadow-rose-600/20 hover:from-rose-500 hover:to-amber-500 transition-all active:scale-95 disabled:opacity-50"
            >
              <Zap className={`h-3.5 w-3.5 ${scanning ? 'animate-spin' : ''}`} />
              {scanning ? 'Scanning Mesh...' : 'Scan for Alerts'}
            </button>
            <button
              onClick={loadData}
              className="flex items-center gap-1.5 rounded-xl border border-gray-800 bg-gray-900/80 px-3 py-2 text-xs font-semibold text-gray-300 hover:bg-gray-800"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
            <button
              onClick={handleMarkAll}
              className="flex items-center gap-1.5 rounded-xl bg-gray-800 px-3.5 py-2 text-xs font-semibold text-gray-200 hover:bg-gray-700 hover:text-white"
            >
              <CheckCheck className="h-3.5 w-3.5 text-emerald-400" />
              Mark All Read
            </button>
          </div>
        }
      />

      {/* Severity Filter Pills */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: 'all', label: 'All Alerts' },
            { id: 'unread', label: 'Unread Only' },
            { id: 'critical', label: 'Critical' },
            { id: 'high', label: 'High' },
            { id: 'medium', label: 'Medium' },
            { id: 'low', label: 'Low / Info' },
          ].map((pill) => (
            <button
              key={pill.id}
              onClick={() => setSeverityFilter(pill.id)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition-all ${
                severityFilter === pill.id
                  ? pill.id === 'critical'
                    ? 'bg-rose-600 text-white shadow-md shadow-rose-600/30'
                    : pill.id === 'high'
                    ? 'bg-amber-600 text-white shadow-md shadow-amber-600/30'
                    : 'bg-blue-600 text-white shadow-md shadow-blue-600/30'
                  : 'border border-gray-800 bg-gray-900/80 text-gray-300 hover:bg-gray-800 hover:text-white'
              }`}
            >
              {pill.label}
            </button>
          ))}
        </div>

        <span className="text-xs text-gray-400">
          Showing <strong className="text-white">{filtered.length}</strong> bulletins
        </span>
      </div>

      <div className="space-y-3">
        {filtered.length > 0 ? (
          filtered.map((n) => {
            const sev = ((n as any).severity || n.type || 'info').toLowerCase();
            const cat = (n as any).category || 'system';

            return (
              <div
                key={n.id}
                className={`flex items-start justify-between gap-4 rounded-2xl border p-4 transition-colors ${
                  n.is_read
                    ? 'border-gray-800/60 bg-gray-900/40 opacity-75'
                    : sev === 'critical' || sev === 'emergency'
                    ? 'border-rose-500/50 bg-rose-950/20 shadow-lg ring-1 ring-rose-500/30'
                    : 'border-blue-500/30 bg-gray-900/90 shadow-md ring-1 ring-blue-500/20'
                }`}
              >
                <div className="flex items-start gap-3.5">
                  <div
                    className={`rounded-xl p-2.5 shrink-0 ${
                      sev === 'critical' || sev === 'emergency'
                        ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                        : sev === 'high' || sev === 'alert'
                        ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                        : 'bg-blue-500/20 text-blue-400 border border-blue-500/30'
                    }`}
                  >
                    {sev === 'critical' || sev === 'emergency' ? (
                      <ShieldAlert className="h-5 w-5" />
                    ) : sev === 'high' || sev === 'alert' ? (
                      <AlertCircle className="h-5 w-5" />
                    ) : (
                      <Info className="h-5 w-5" />
                    )}
                  </div>

                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="text-sm font-bold text-white">{n.title}</h4>
                      <Badge variant={getSeverityBadgeVariant(sev)} size="sm">
                        {sev.toUpperCase()}
                      </Badge>
                      {cat && (
                        <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-gray-800 text-gray-400 border border-gray-700">
                          {cat}
                        </span>
                      )}
                      {!n.is_read && (
                        <span className="h-2 w-2 rounded-full bg-blue-500 ring-2 ring-blue-500/40" />
                      )}
                    </div>
                    <p className="text-xs text-gray-300 mt-1 leading-relaxed">{n.message}</p>
                    <span className="text-[10px] text-gray-500 mt-2 block">
                      {formatDateTime(n.created_at)}
                    </span>
                  </div>
                </div>

                {!n.is_read && (
                  <button
                    onClick={() => handleMarkAsRead(n.id)}
                    className="rounded-xl border border-gray-800 bg-gray-800/60 px-3 py-1.5 text-xs font-semibold text-gray-300 hover:bg-gray-800 hover:text-white shrink-0 flex items-center gap-1"
                  >
                    <Check className="h-3.5 w-3.5 text-blue-400" />
                    Dismiss
                  </button>
                )}
              </div>
            );
          })
        ) : (
          <div className="rounded-2xl border border-gray-800 bg-gray-900/60 p-12 text-center text-gray-400">
            <Bell className="w-8 h-8 mx-auto text-gray-600 mb-2" />
            <p className="font-semibold text-gray-300">No notifications to display</p>
            <p className="text-xs text-gray-500 mt-1">
              Click &quot;Scan for Alerts&quot; above to evaluate all urban thresholds in real time.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
