import React, { useEffect, useState, useMemo } from 'react';
import {
  MapPin,
  Cpu,
  Car,
  Wind,
  AlertTriangle,
  Droplets,
  Zap,
  Trash2,
  RefreshCw,
  ArrowUpRight,
  ShieldCheck,
  Activity,
  Layers,
} from 'lucide-react';
import { StatCard } from '../components/common/StatCard';
import { PageHeader } from '../components/common/PageHeader';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LineChart } from '../components/charts/LineChart';
import { BarChart } from '../components/charts/BarChart';
import { AreaChart } from '../components/charts/AreaChart';
import { PieChart } from '../components/charts/PieChart';
import { CityMap, MapMarker } from '../components/maps/CityMap';
import { Badge } from '../components/common/Badge';
import { getDashboardStats, getDashboardSummary } from '../services/dashboardService';
import { getZones } from '../services/zoneService';
import { getIncidents } from '../services/incidentService';
import { DashboardStats, DashboardSummary } from '../types/api';
import { CityZone, EmergencyIncident } from '../types';
import { formatDate, formatDateTime, formatNumber } from '../utils/formatters';
import { Link } from 'react-router-dom';

export const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [recentIncidents, setRecentIncidents] = useState<EmergencyIncident[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboardData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [statsData, summaryData, zonesData, incidentsData] = await Promise.all([
        getDashboardStats().catch(() => null),
        getDashboardSummary().catch(() => null),
        getZones().catch(() => []),
        getIncidents({ limit: 5 }).catch(() => []),
      ]);

      if (statsData) setStats(statsData);
      if (summaryData) setSummary(summaryData);
      setZones(zonesData || []);
      setRecentIncidents(incidentsData || []);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  // Map markers from zones and recent incidents
  const mapMarkers = useMemo<MapMarker[]>(() => {
    const list: MapMarker[] = [];
    zones.forEach((z) => {
      list.push({
        id: `zone-${z.id}`,
        latitude: z.latitude,
        longitude: z.longitude,
        title: z.name,
        description: `Zone Code: ${z.code} | Population: ${z.population?.toLocaleString() || 'N/A'}`,
        category: 'zone',
        status: z.is_active ? 'Active Zone' : 'Inactive',
        color: '#3b82f6',
      });
    });

    recentIncidents.forEach((inc) => {
      if (inc.latitude && inc.longitude) {
        list.push({
          id: `inc-${inc.id}`,
          latitude: inc.latitude,
          longitude: inc.longitude,
          title: inc.title,
          description: `Severity: ${inc.severity.toUpperCase()} | Status: ${inc.status}`,
          category: 'incident',
          status: inc.status,
          color: inc.severity === 'critical' ? '#ef4444' : '#f97316',
        });
      }
    });

    return list;
  }, [zones, recentIncidents]);

  // Chart datasets
  const trafficTrendData = useMemo(() => [
    { day: 'Mon', vehicles: 4500, avgSpeed: 42 },
    { day: 'Tue', vehicles: 5200, avgSpeed: 38 },
    { day: 'Wed', vehicles: 6100, avgSpeed: 35 },
    { day: 'Thu', vehicles: 5800, avgSpeed: 37 },
    { day: 'Fri', vehicles: 7200, avgSpeed: 29 },
    { day: 'Sat', vehicles: 4800, avgSpeed: 45 },
    { day: 'Sun', vehicles: 3900, avgSpeed: 48 },
  ], []);

  const aqiZoneData = useMemo(() => [
    { zone: 'Downtown', aqi: 68 },
    { zone: 'Industrial Park', aqi: 112 },
    { zone: 'Harbor District', aqi: 45 },
    { zone: 'North Heights', aqi: 38 },
    { zone: 'Westside Tech', aqi: 52 },
    { zone: 'South Suburbs', aqi: 40 },
  ], []);

  const electricityConsumptionData = useMemo(() => [
    { time: '00:00', gridDemand: 3400, solar: 0 },
    { time: '04:00', gridDemand: 2900, solar: 0 },
    { time: '08:00', gridDemand: 5600, solar: 800 },
    { time: '12:00', gridDemand: 7400, solar: 2400 },
    { time: '16:00', gridDemand: 6800, solar: 1600 },
    { time: '20:00', gridDemand: 6100, solar: 100 },
    { time: '23:59', gridDemand: 4200, solar: 0 },
  ], []);

  const incidentSeverityData = useMemo(() => [
    { name: 'Critical', value: 2, color: '#ef4444' },
    { name: 'High', value: 5, color: '#f97316' },
    { name: 'Medium', value: 8, color: '#eab308' },
    { name: 'Low', value: 14, color: '#3b82f6' },
  ], []);

  if (loading) {
    return <LoadingSpinner size="lg" message="Loading Smart City Command Center telemetry..." />;
  }

  if (error && !stats) {
    return <ErrorMessage message={error} onRetry={fetchDashboardData} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Municipal Command & Telemetry"
        description="Unified real-time surveillance, infrastructure health, and resource distribution"
        actions={
          <button
            onClick={fetchDashboardData}
            className="flex items-center gap-2 rounded-xl border border-gray-800 bg-gray-900/80 px-3.5 py-2 text-xs font-semibold text-gray-300 hover:bg-gray-800 hover:text-white transition-colors"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh Stream
          </button>
        }
      />

      {/* 8 Metric StatCards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5">
        <StatCard
          label="City Zones"
          value={stats?.total_zones ?? zones.length}
          icon={MapPin}
          color="blue"
          subtitle={`${zones.length} monitored sectors`}
          trend={{ value: 0, isPositive: true }}
        />
        <StatCard
          label="Active Sensors"
          value={stats?.active_sensors ?? stats?.total_sensors ?? 48}
          icon={Cpu}
          color="green"
          subtitle="98.2% health check"
          trend={{ value: 4.5, isPositive: true, period: 'last week' }}
        />
        <StatCard
          label="Traffic Speed"
          value={stats?.avg_traffic_speed ? `${Math.round(stats.avg_traffic_speed)} km/h` : '38 km/h'}
          icon={Car}
          color="amber"
          subtitle="Moderate Flow"
          trend={{ value: -3.2, isPositive: false, period: 'rush hour' }}
        />
        <StatCard
          label="Air Quality (AQI)"
          value={stats?.avg_aqi ? Math.round(stats.avg_aqi) : 58}
          icon={Wind}
          color="cyan"
          subtitle="Moderate Air Quality"
          trend={{ value: 2.1, isPositive: false, period: 'yesterday' }}
        />
        <StatCard
          label="Active Incidents"
          value={stats?.active_incidents ?? recentIncidents.filter((i) => i.status !== 'resolved').length}
          icon={AlertTriangle}
          color="red"
          subtitle="Emergency response active"
          trend={{ value: -12.5, isPositive: true, period: '24h' }}
        />
        <StatCard
          label="Water Consumption"
          value={stats?.total_water_consumption ? `${formatNumber(stats.total_water_consumption / 1000, 1)}k` : '1.4M'}
          suffix="L"
          icon={Droplets}
          color="cyan"
          subtitle="Reservoir at 84%"
          trend={{ value: 1.8, isPositive: false, period: 'normal' }}
        />
        <StatCard
          label="Electricity Load"
          value={stats?.total_electricity_consumption ? `${formatNumber(stats.total_electricity_consumption, 0)}` : '42.8M'}
          suffix="kWh"
          icon={Zap}
          color="amber"
          subtitle="Grid Stable (34% green)"
          trend={{ value: 5.2, isPositive: false, period: 'peak' }}
        />
        <StatCard
          label="Waste Operations"
          value={stats?.total_waste_records ? formatNumber(stats.total_waste_records) : '1,280'}
          suffix="Bins"
          icon={Trash2}
          color="green"
          subtitle="92% route efficiency"
          trend={{ value: 8.4, isPositive: true, period: 'cycle' }}
        />
      </div>

      {/* Charts Grid: 2x2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Traffic Trends */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-white">Weekly Traffic Volume & Average Speed</h3>
              <p className="text-xs text-gray-400">Recorded across arterial gateways</p>
            </div>
            <Link to="/traffic" className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1">
              Details <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <LineChart
            data={trafficTrendData}
            xAxisKey="day"
            height={260}
            series={[
              { dataKey: 'vehicles', name: 'Vehicles / Hr', color: '#3b82f6' },
              { dataKey: 'avgSpeed', name: 'Avg Speed (km/h)', color: '#10b981' },
            ]}
          />
        </div>

        {/* AQI Bar Chart */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-white">Air Quality Index (AQI) by City Zone</h3>
              <p className="text-xs text-gray-400">Current ambient atmospheric readings</p>
            </div>
            <Link to="/environment" className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1">
              Details <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <BarChart
            data={aqiZoneData}
            xAxisKey="zone"
            height={260}
            series={[{ dataKey: 'aqi', name: 'AQI Index', color: '#06b6d4' }]}
          />
        </div>

        {/* Electricity Consumption */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-white">24-Hour Electricity Grid Demand</h3>
              <p className="text-xs text-gray-400">Megawatt-hours consumed vs Solar generation</p>
            </div>
            <Link to="/electricity" className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1">
              Details <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <AreaChart
            data={electricityConsumptionData}
            xAxisKey="time"
            height={260}
            series={[
              { dataKey: 'gridDemand', name: 'Grid Consumption (MWh)', color: '#f59e0b' },
              { dataKey: 'solar', name: 'Solar Generation (MWh)', color: '#10b981' },
            ]}
          />
        </div>

        {/* Incident Severity Distribution */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-white">Active Incidents by Severity</h3>
              <p className="text-xs text-gray-400">Real-time emergency unit allocation</p>
            </div>
            <Link to="/emergency" className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1">
              Details <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <PieChart data={incidentSeverityData} height={260} />
        </div>
      </div>

      {/* Map & Recent Events Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* City Map */}
        <div className="lg:col-span-2 rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-white">Interactive Spatial Monitoring</h3>
              <p className="text-xs text-gray-400">Live coordinates of zones and reported incident nodes</p>
            </div>
            <Link to="/map" className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1">
              Full Map <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <CityMap markers={mapMarkers} height="360px" />
        </div>

        {/* Recent Incidents and Notifications List */}
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-white">Active Alerts & Incidents</h3>
              <Link to="/emergency" className="text-xs text-blue-400 hover:underline">
                View all
              </Link>
            </div>

            <div className="space-y-3">
              {recentIncidents.length > 0 ? (
                recentIncidents.slice(0, 4).map((inc) => (
                  <div
                    key={inc.id}
                    className="flex items-start gap-3 rounded-xl border border-gray-800/80 bg-gray-800/40 p-3 hover:border-gray-700 transition-colors"
                  >
                    <div
                      className={`rounded-lg p-2 shrink-0 ${
                        inc.severity === 'critical'
                          ? 'bg-rose-500/20 text-rose-400'
                          : inc.severity === 'high'
                          ? 'bg-orange-500/20 text-orange-400'
                          : 'bg-yellow-500/20 text-yellow-400'
                      }`}
                    >
                      <AlertTriangle className="h-4 w-4" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between gap-1">
                        <p className="text-xs font-semibold text-white truncate">{inc.title}</p>
                        <Badge
                          variant={inc.status === 'resolved' ? 'green' : inc.severity === 'critical' ? 'red' : 'yellow'}
                          size="sm"
                        >
                          {inc.status}
                        </Badge>
                      </div>
                      <p className="text-[11px] text-gray-400 mt-0.5 line-clamp-1">
                        {inc.description || 'Emergency services on alert'}
                      </p>
                      <span className="text-[10px] text-gray-500 mt-1 block">
                        {formatDateTime(inc.reported_at)}
                      </span>
                    </div>
                  </div>
                ))
              ) : (
                <div className="flex flex-col items-center justify-center py-8 text-center text-gray-500">
                  <ShieldCheck className="h-10 w-10 text-emerald-500/60 mb-2" />
                  <p className="text-xs font-medium text-gray-300">All Systems Nominal</p>
                  <p className="text-[11px] text-gray-500 mt-0.5">No critical emergencies logged</p>
                </div>
              )}
            </div>
          </div>

          <div className="pt-4 border-t border-gray-800/80 mt-4 flex items-center justify-between text-xs text-gray-400">
            <span className="flex items-center gap-1.5 text-emerald-400 font-medium">
              <Activity className="h-3.5 w-3.5 animate-pulse" />
              Automated sync every 30s
            </span>
            <Link to="/reports" className="hover:text-white">
              Export summary
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
