import React, { useState } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { useTheme } from '../contexts/ThemeContext';
import { Settings, Save, Shield, Database, Radio, BellRing, Monitor } from 'lucide-react';
import toast from 'react-hot-toast';

export const SettingsPage: React.FC = () => {
  const { theme, toggleTheme } = useTheme();

  // Settings form states
  const [autoRefreshSecs, setAutoRefreshSecs] = useState<number>(30);
  const [criticalAqiThreshold, setCriticalAqiThreshold] = useState<number>(150);
  const [congestionThresholdSpeed, setCongestionThresholdSpeed] = useState<number>(20);
  const [emergencyAutoDispatch, setEmergencyAutoDispatch] = useState<boolean>(true);
  const [soundAlarms, setSoundAlarms] = useState<boolean>(false);
  const [retentionDays, setRetentionDays] = useState<number>(90);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    toast.success('Centralized command parameters persisted');
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        title="Command Center Parameters & System Configuration"
        description="Threshold parameters, alert triggers, data retention policies, and sensory telemetry poll intervals"
      />

      <form onSubmit={handleSave} className="space-y-6">
        {/* Telemetry Stream Settings */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/80 p-6 backdrop-blur-sm">
          <div className="flex items-center gap-3 pb-4 border-b border-gray-800 mb-5">
            <Radio className="w-5 h-5 text-blue-500" />
            <h3 className="text-base font-bold text-white">Telemetry & Stream Cadence</h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-gray-400 mb-1.5">
                Stream Polling Interval (Seconds)
              </label>
              <input
                type="number"
                value={autoRefreshSecs}
                onChange={(e) => setAutoRefreshSecs(Number(e.target.value))}
                min={5}
                max={300}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/60 px-4 py-2.5 text-sm text-white"
              />
              <span className="text-[11px] text-gray-500 mt-1 block">
                Controls live dashboard polling interval (Min: 5s, Max: 300s)
              </span>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-gray-400 mb-1.5">
                Telemetry Log Retention (Days)
              </label>
              <input
                type="number"
                value={retentionDays}
                onChange={(e) => setRetentionDays(Number(e.target.value))}
                min={7}
                max={365}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/60 px-4 py-2.5 text-sm text-white"
              />
              <span className="text-[11px] text-gray-500 mt-1 block">
                Raw time-series storage before automated archive compression
              </span>
            </div>
          </div>
        </div>

        {/* Automatic Alarm Thresholds */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/80 p-6 backdrop-blur-sm">
          <div className="flex items-center gap-3 pb-4 border-b border-gray-800 mb-5">
            <BellRing className="w-5 h-5 text-amber-500" />
            <h3 className="text-base font-bold text-white">Automated Hazard Triggers</h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-gray-400 mb-1.5">
                Hazardous AQI Alert Floor
              </label>
              <input
                type="number"
                value={criticalAqiThreshold}
                onChange={(e) => setCriticalAqiThreshold(Number(e.target.value))}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/60 px-4 py-2.5 text-sm text-white"
              />
              <span className="text-[11px] text-gray-500 mt-1 block">
                Triggers city health public advisory broadcast
              </span>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-gray-400 mb-1.5">
                Gridlock Speed Floor (km/h)
              </label>
              <input
                type="number"
                value={congestionThresholdSpeed}
                onChange={(e) => setCongestionThresholdSpeed(Number(e.target.value))}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/60 px-4 py-2.5 text-sm text-white"
              />
              <span className="text-[11px] text-gray-500 mt-1 block">
                Speeds below this trigger automated signal retiming
              </span>
            </div>
          </div>

          <div className="mt-4 pt-4 border-t border-gray-800/80 space-y-3">
            <label className="flex items-center gap-3 text-sm text-gray-200 cursor-pointer">
              <input
                type="checkbox"
                checked={emergencyAutoDispatch}
                onChange={(e) => setEmergencyAutoDispatch(e.target.checked)}
                className="rounded text-blue-600 focus:ring-blue-500"
              />
              <span>Enable AI Pre-dispatching for Critical 911 Incidents</span>
            </label>

            <label className="flex items-center gap-3 text-sm text-gray-200 cursor-pointer">
              <input
                type="checkbox"
                checked={soundAlarms}
                onChange={(e) => setSoundAlarms(e.target.checked)}
                className="rounded text-blue-600 focus:ring-blue-500"
              />
              <span>Play audible klaxon tone on Severity 1 emergencies</span>
            </label>
          </div>
        </div>

        {/* Interface Preferences */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/80 p-6 backdrop-blur-sm">
          <div className="flex items-center gap-3 pb-4 border-b border-gray-800 mb-5">
            <Monitor className="w-5 h-5 text-purple-500" />
            <h3 className="text-base font-bold text-white">Visual Interface & Theme</h3>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-semibold text-white">Command Center Display Mode</p>
              <p className="text-xs text-gray-400">Current visual style: {theme === 'dark' ? 'Night Tactical Dark' : 'Daylight High-Contrast'}</p>
            </div>
            <button
              type="button"
              onClick={toggleTheme}
              className="px-4 py-2 rounded-xl border border-gray-700 bg-gray-800 text-xs font-semibold text-white hover:bg-gray-700"
            >
              Toggle to {theme === 'dark' ? 'Light' : 'Dark'} Mode
            </button>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            className="flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white shadow-xl shadow-blue-500/25 hover:bg-blue-500 transition-all cursor-pointer"
          >
            <Save className="h-4 w-4" />
            Save Command Parameters
          </button>
        </div>
      </form>
    </div>
  );
};
