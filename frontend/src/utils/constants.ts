export const APP_NAME = "Smart City Intelligence System";
export const APP_SHORT_NAME = "SCIS";
export const DEFAULT_CITY_COORDINATES: [number, number] = [40.7128, -74.0060]; // New York City default center

export const CONGESTION_COLORS = {
  low: { bg: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30', hex: '#10b981' },
  moderate: { bg: 'bg-amber-500/10 text-amber-400 border-amber-500/30', hex: '#f59e0b' },
  high: { bg: 'bg-orange-500/10 text-orange-400 border-orange-500/30', hex: '#f97316' },
  severe: { bg: 'bg-rose-500/10 text-rose-400 border-rose-500/30', hex: '#ef4444' },
};

export const SEVERITY_COLORS = {
  low: { bg: 'bg-blue-500/10 text-blue-400 border-blue-500/30', hex: '#3b82f6' },
  medium: { bg: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30', hex: '#eab308' },
  high: { bg: 'bg-orange-500/10 text-orange-400 border-orange-500/30', hex: '#f97316' },
  critical: { bg: 'bg-rose-500/10 text-rose-400 border-rose-500/30', hex: '#ef4444' },
};

export const STATUS_COLORS = {
  online: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  offline: 'bg-gray-500/10 text-gray-400 border-gray-500/30',
  maintenance: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
  fault: 'bg-rose-500/10 text-rose-400 border-rose-500/30',
  reported: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
  dispatched: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
  on_scene: 'bg-purple-500/10 text-purple-400 border-purple-500/30',
  resolved: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  closed: 'bg-gray-500/10 text-gray-400 border-gray-500/30',
};

export const AQI_LEVELS = [
  { max: 50, label: 'Good', color: '#10b981', text: 'text-emerald-400' },
  { max: 100, label: 'Moderate', color: '#f59e0b', text: 'text-amber-400' },
  { max: 150, label: 'Unhealthy for Sensitive Groups', color: '#f97316', text: 'text-orange-400' },
  { max: 200, label: 'Unhealthy', color: '#ef4444', text: 'text-rose-500' },
  { max: 300, label: 'Very Unhealthy', color: '#8b5cf6', text: 'text-purple-400' },
  { max: 500, label: 'Hazardous', color: '#7f1d1d', text: 'text-rose-900' },
];

export const CHART_COLORS = [
  '#3b82f6', // blue
  '#10b981', // green
  '#f59e0b', // amber
  '#ef4444', // red
  '#8b5cf6', // purple
  '#06b6d4', // cyan
  '#ec4899', // pink
  '#6366f1', // indigo
];
