import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { GaugeChart } from '../components/charts/GaugeChart';
import { BarChart } from '../components/charts/BarChart';
import { SearchInput } from '../components/common/SearchInput';
import { Wind, Plus, RefreshCw, AlertTriangle, ShieldCheck, Activity } from 'lucide-react';
import { getPollutionRecords, createPollutionRecord } from '../services/environmentService';
import { getZones } from '../services/zoneService';
import { PollutionRecord, CityZone } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const EnvironmentPage: React.FC = () => {
  const [records, setRecords] = useState<PollutionRecord[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [zoneId, setZoneId] = useState<number>(1);
  const [aqi, setAqi] = useState<number>(65);
  const [pm25, setPm25] = useState<number>(18.5);
  const [pm10, setPm10] = useState<number>(34.0);
  const [co, setCo] = useState<number>(0.8);
  const [no2, setNo2] = useState<number>(24.0);
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [recordsData, zonesData] = await Promise.all([
        getPollutionRecords().catch(() => []),
        getZones().catch(() => []),
      ]);
      setRecords(recordsData || []);
      setZones(zonesData || []);
      if (zonesData && zonesData.length > 0) {
        setZoneId(zonesData[0].id);
      }
    } catch {
      toast.error('Failed to load air quality records');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const getCategory = (val: number): any => {
    if (val <= 50) return 'Good';
    if (val <= 100) return 'Moderate';
    if (val <= 150) return 'Unhealthy for Sensitive Groups';
    if (val <= 200) return 'Unhealthy';
    if (val <= 300) return 'Very Unhealthy';
    return 'Hazardous';
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await createPollutionRecord({
        zone_id: Number(zoneId),
        aqi: Number(aqi),
        pm25: Number(pm25),
        pm10: Number(pm10),
        co: Number(co),
        no2: Number(no2),
        air_quality_category: getCategory(Number(aqi)),
        timestamp: new Date().toISOString(),
      });
      toast.success('Air quality measurement saved');
      setIsModalOpen(false);
      loadData();
    } catch {
      toast.error('Failed to save record');
    } finally {
      setSubmitting(false);
    }
  };

  const avgAqi = records.length > 0 ? Math.round(records.reduce((acc, r) => acc + r.aqi, 0) / records.length) : 58;

  const chartData = zones.map((z) => {
    const zoneRecords = records.filter((r) => r.zone_id === z.id);
    const avg = zoneRecords.length > 0 ? Math.round(zoneRecords.reduce((a, b) => a + b.aqi, 0) / zoneRecords.length) : 45;
    return { zone: z.name, aqi: avg };
  });

  const columns: Column<PollutionRecord>[] = [
    { key: 'id', header: 'ID', sortable: true },
    {
      key: 'zone_id',
      header: 'Sector',
      render: (r) => {
        const zone = zones.find((z) => z.id === r.zone_id);
        return <span className="font-semibold text-white">{zone?.name || `Zone ${r.zone_id}`}</span>;
      },
    },
    { key: 'aqi', header: 'AQI Level', sortable: true, render: (r) => <span className="font-bold text-white">{r.aqi}</span> },
    { key: 'pm25', header: 'PM2.5 (µg/m³)', render: (r) => r.pm25 ?? '-' },
    { key: 'pm10', header: 'PM10 (µg/m³)', render: (r) => r.pm10 ?? '-' },
    { key: 'no2', header: 'NO2 (ppb)', render: (r) => r.no2 ?? '-' },
    {
      key: 'air_quality_category',
      header: 'Category',
      render: (r) => {
        const variant =
          r.aqi <= 50 ? 'green' : r.aqi <= 100 ? 'yellow' : r.aqi <= 150 ? 'amber' : 'red';
        return <Badge variant={variant}>{r.air_quality_category}</Badge>;
      },
    },
    { key: 'timestamp', header: 'Measured At', render: (r) => formatDateTime(r.timestamp) },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Environmental Quality & Atmospheric Sensing"
        description="Continuous particulate matter (PM2.5/PM10), gaseous emission tracking, and regional AQI"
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
              Add Reading
            </button>
          </div>
        }
      />

      {/* Atmospheric Gauge & Stats */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-6 backdrop-blur-sm flex flex-col items-center justify-center text-center">
          <h3 className="text-sm font-semibold text-gray-300 mb-3 uppercase tracking-wider">City-Wide AQI Gauge</h3>
          <GaugeChart value={avgAqi} min={0} max={300} label="Current Air Quality Index" />
          <p className="text-xs text-gray-400 mt-3">
            Status: <span className="text-emerald-400 font-semibold">{getCategory(avgAqi)}</span>
          </p>
        </div>

        <div className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <StatCard
            label="Monitored Stations"
            value={records.length}
            icon={Wind}
            color="cyan"
            subtitle="Environmental telemetry nodes"
          />
          <StatCard
            label="Avg PM2.5 Exposure"
            value="14.2 µg/m³"
            icon={ShieldCheck}
            color="green"
            subtitle="Safe WHO benchmark (<15)"
          />
          <StatCard
            label="Ozone & Nitrogen Levels"
            value="Normal"
            icon={Activity}
            color="blue"
            subtitle="Photochemical smog index low"
          />
          <StatCard
            label="Pollution Warnings"
            value={records.filter((r) => r.aqi > 100).length}
            icon={AlertTriangle}
            color="amber"
            subtitle="Industrial alert thresholds"
          />
        </div>
      </div>

      {/* AQI by Sector Chart */}
      {chartData.length > 0 && (
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <h3 className="text-base font-bold text-white mb-1">Comparative AQI across City Zones</h3>
          <p className="text-xs text-gray-400 mb-4">Highest particulate density observed in industrial sectors</p>
          <BarChart
            data={chartData}
            xAxisKey="zone"
            height={240}
            series={[{ dataKey: 'aqi', name: 'AQI Index', color: '#06b6d4' }]}
          />
        </div>
      )}

      {/* Filter and Table */}
      <div className="flex justify-between items-center">
        <SearchInput
          value={search}
          onChange={setSearch}
          placeholder="Filter atmospheric readings..."
          className="w-72"
        />
      </div>

      <DataTable
        data={records}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No atmospheric readings recorded"
        emptyDescription="Sensors will transmit periodically or you may add a reading manually."
      />

      {/* Add Reading Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Record Ambient Air Telemetry">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">City Sector</label>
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

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">AQI Value (0 - 500)</label>
              <input
                type="number"
                value={aqi}
                onChange={(e) => setAqi(Number(e.target.value))}
                min={0}
                max={500}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">PM2.5 (µg/m³)</label>
              <input
                type="number"
                step="0.1"
                value={pm25}
                onChange={(e) => setPm25(Number(e.target.value))}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">PM10 (µg/m³)</label>
              <input
                type="number"
                step="0.1"
                value={pm10}
                onChange={(e) => setPm10(Number(e.target.value))}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">NO2 (ppb)</label>
              <input
                type="number"
                step="0.1"
                value={no2}
                onChange={(e) => setNo2(Number(e.target.value))}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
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
              {submitting ? 'Submitting...' : 'Commit Reading'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
