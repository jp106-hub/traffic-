import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { LineChart } from '../components/charts/LineChart';
import { SearchInput } from '../components/common/SearchInput';
import { FilterDropdown } from '../components/common/FilterDropdown';
import { Car, Plus, RefreshCw, AlertCircle, Gauge, Activity } from 'lucide-react';
import { getTrafficRecords, getTrafficSummary, createTrafficRecord } from '../services/trafficService';
import { getZones } from '../services/zoneService';
import { TrafficRecord, CityZone } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const TrafficPage: React.FC = () => {
  const [records, setRecords] = useState<TrafficRecord[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [congestionFilter, setCongestionFilter] = useState('all');
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form state
  const [zoneId, setZoneId] = useState<number>(1);
  const [intersection, setIntersection] = useState('');
  const [vehicleCount, setVehicleCount] = useState<number>(120);
  const [avgSpeed, setAvgSpeed] = useState<number>(45);
  const [congestionLevel, setCongestionLevel] = useState<'low' | 'moderate' | 'high' | 'severe'>('moderate');
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [recordsData, zonesData] = await Promise.all([
        getTrafficRecords().catch(() => []),
        getZones().catch(() => []),
      ]);
      setRecords(recordsData || []);
      setZones(zonesData || []);
      if (zonesData && zonesData.length > 0) {
        setZoneId(zonesData[0].id);
      }
    } catch {
      toast.error('Failed to load traffic data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await createTrafficRecord({
        zone_id: Number(zoneId),
        intersection_name: intersection || undefined,
        vehicle_count: Number(vehicleCount),
        avg_speed: Number(avgSpeed),
        congestion_level: congestionLevel,
        incident_reported: false,
        timestamp: new Date().toISOString(),
      });
      toast.success('Traffic telemetry record created');
      setIsModalOpen(false);
      setIntersection('');
      loadData();
    } catch {
      toast.error('Failed to save record');
    } finally {
      setSubmitting(false);
    }
  };

  const filteredRecords = records.filter((rec) => {
    const matchesSearch =
      !search ||
      (rec.intersection_name && rec.intersection_name.toLowerCase().includes(search.toLowerCase())) ||
      rec.zone_id.toString().includes(search);
    const matchesCongestion = congestionFilter === 'all' || rec.congestion_level === congestionFilter;
    return matchesSearch && matchesCongestion;
  });

  const chartData = records.slice(0, 10).reverse().map((r, i) => ({
    time: r.intersection_name || `Point ${i + 1}`,
    vehicles: r.vehicle_count,
    speed: r.avg_speed,
  }));

  const columns: Column<TrafficRecord>[] = [
    { key: 'id', header: 'ID', sortable: true },
    {
      key: 'zone_id',
      header: 'Zone',
      render: (r) => {
        const zone = zones.find((z) => z.id === r.zone_id);
        return <span className="font-medium text-white">{zone?.name || `Zone ${r.zone_id}`}</span>;
      },
    },
    { key: 'intersection_name', header: 'Intersection / Node', render: (r) => r.intersection_name || 'Main Corridor' },
    { key: 'vehicle_count', header: 'Vehicles / Hr', sortable: true, render: (r) => `${r.vehicle_count} vph` },
    { key: 'avg_speed', header: 'Avg Speed', sortable: true, render: (r) => `${r.avg_speed} km/h` },
    {
      key: 'congestion_level',
      header: 'Congestion',
      render: (r) => {
        const variant =
          r.congestion_level === 'low'
            ? 'green'
            : r.congestion_level === 'moderate'
            ? 'amber'
            : r.congestion_level === 'high'
            ? 'yellow'
            : 'red';
        return <Badge variant={variant}>{r.congestion_level.toUpperCase()}</Badge>;
      },
    },
    { key: 'timestamp', header: 'Logged At', render: (r) => formatDateTime(r.timestamp) },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Traffic Flow & Congestion Control"
        description="Real-time vehicle density monitoring, signal control telemetry, and speed tracking"
        actions={
          <div className="flex gap-2">
            <button
              onClick={loadData}
              className="flex items-center gap-1.5 rounded-xl border border-gray-800 bg-gray-900/80 px-3 py-2 text-xs font-semibold text-gray-300 hover:bg-gray-800"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
            <button
              onClick={() => setIsModalOpen(true)}
              className="flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white shadow-lg shadow-blue-500/20 hover:bg-blue-500"
            >
              <Plus className="h-3.5 w-3.5" />
              Log Traffic Record
            </button>
          </div>
        }
      />

      {/* Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard
          label="Total Records"
          value={records.length}
          icon={Car}
          color="blue"
          subtitle="Monitored corridors"
        />
        <StatCard
          label="Avg Flow Velocity"
          value={
            records.length > 0
              ? `${Math.round(records.reduce((acc, r) => acc + r.avg_speed, 0) / records.length)} km/h`
              : '41 km/h'
          }
          icon={Gauge}
          color="green"
          subtitle="Nominal highway threshold"
        />
        <StatCard
          label="Severe Congestion Alerts"
          value={records.filter((r) => r.congestion_level === 'severe').length}
          icon={AlertCircle}
          color="red"
          subtitle="Bottlenecks detected"
        />
      </div>

      {/* Traffic Flow Chart */}
      {chartData.length > 0 && (
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <h3 className="text-base font-bold text-white mb-1">Intersection Vehicle Velocity vs Count</h3>
          <p className="text-xs text-gray-400 mb-4">Correlation between volume and slowdowns</p>
          <LineChart
            data={chartData}
            xAxisKey="time"
            height={240}
            series={[
              { dataKey: 'vehicles', name: 'Vehicle Count', color: '#3b82f6' },
              { dataKey: 'speed', name: 'Speed (km/h)', color: '#10b981' },
            ]}
          />
        </div>
      )}

      {/* Controls */}
      <div className="flex flex-col sm:flex-row gap-3 items-center justify-between">
        <SearchInput
          value={search}
          onChange={setSearch}
          placeholder="Filter by intersection or zone..."
          className="w-full sm:w-72"
        />
        <FilterDropdown
          label="Congestion"
          value={congestionFilter}
          onChange={setCongestionFilter}
          options={[
            { value: 'all', label: 'All Levels' },
            { value: 'low', label: 'Low' },
            { value: 'moderate', label: 'Moderate' },
            { value: 'high', label: 'High' },
            { value: 'severe', label: 'Severe' },
          ]}
        />
      </div>

      {/* Data Table */}
      <DataTable
        data={filteredRecords}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No traffic records recorded"
        emptyDescription="Use 'Log Traffic Record' to register telemetry points."
      />

      {/* Modal Form */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Log Traffic Measurement">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">City Zone</label>
            <select
              value={zoneId}
              onChange={(e) => setZoneId(Number(e.target.value))}
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            >
              {zones.map((z) => (
                <option key={z.id} value={z.id}>
                  {z.name} ({z.code})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Intersection / Road Name</label>
            <input
              type="text"
              value={intersection}
              onChange={(e) => setIntersection(e.target.value)}
              placeholder="5th Ave & 42nd St"
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Vehicle Count (vph)</label>
              <input
                type="number"
                value={vehicleCount}
                onChange={(e) => setVehicleCount(Number(e.target.value))}
                min={0}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Average Speed (km/h)</label>
              <input
                type="number"
                value={avgSpeed}
                onChange={(e) => setAvgSpeed(Number(e.target.value))}
                min={0}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Congestion Status</label>
            <select
              value={congestionLevel}
              onChange={(e) => setCongestionLevel(e.target.value as any)}
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            >
              <option value="low">Low Flow</option>
              <option value="moderate">Moderate</option>
              <option value="high">High Congestion</option>
              <option value="severe">Severe Gridlock</option>
            </select>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-gray-800">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="rounded-xl px-4 py-2 text-xs font-semibold text-gray-400 hover:text-white"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500"
            >
              {submitting ? 'Saving...' : 'Save Telemetry'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
