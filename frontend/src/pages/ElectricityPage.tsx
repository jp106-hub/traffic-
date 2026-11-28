import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { AreaChart } from '../components/charts/AreaChart';
import { BarChart } from '../components/charts/BarChart';
import { Zap, Plus, RefreshCw, Activity, DollarSign, BatteryCharging } from 'lucide-react';
import { getElectricityRecords, createElectricityRecord } from '../services/electricityService';
import { getZones } from '../services/zoneService';
import { ElectricityRecord, CityZone } from '../types';
import { formatDateTime, formatNumber } from '../utils/formatters';
import toast from 'react-hot-toast';

export const ElectricityPage: React.FC = () => {
  const [records, setRecords] = useState<ElectricityRecord[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [zoneId, setZoneId] = useState<number>(1);
  const [consumption, setConsumption] = useState<number>(1250);
  const [peakLoad, setPeakLoad] = useState<number>(320);
  const [buildingType, setBuildingType] = useState<string>('commercial');
  const [meterId, setMeterId] = useState<string>('MTR-1001');
  const [cost, setCost] = useState<number>(150);
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [recordsData, zonesData] = await Promise.all([
        getElectricityRecords().catch(() => []),
        getZones().catch(() => []),
      ]);
      setRecords(Array.isArray(recordsData) ? recordsData : []);
      setZones(Array.isArray(zonesData) ? zonesData : []);
      if (Array.isArray(zonesData) && zonesData.length > 0) setZoneId(zonesData[0].id);
    } catch {
      toast.error('Failed to load power grid records');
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
      await createElectricityRecord({
        zone_id: Number(zoneId),
        consumption_kwh: Number(consumption),
        peak_load_kw: Number(peakLoad),
        building_type: buildingType,
        meter_id: meterId,
        cost: Number(cost),
      });
      toast.success('Power grid telemetry logged');
      setIsModalOpen(false);
      loadData();
    } catch {
      toast.error('Failed to save power record');
    } finally {
      setSubmitting(false);
    }
  };

  const totalConsumption = records.reduce((acc, r) => acc + (r.consumption_kwh || 0), 0);
  const totalCost = records.reduce((acc, r) => acc + (r.cost || 0), 0);
  const avgPeak = records.length > 0
    ? records.reduce((acc, r) => acc + (r.peak_load_kw ?? r.peak_demand_kw ?? 0), 0) / records.length
    : 0;

  const zoneComparisonData = zones.map((z) => {
    const zoneRecords = records.filter((r) => r.zone_id === z.id);
    const sum = zoneRecords.reduce((acc, r) => acc + (r.consumption_kwh || 0), 0);
    return { zone: z.name, consumption: Math.round(sum) };
  });

  const timeSeriesData = records.slice(0, 12).reverse().map((r, i) => ({
    time: `T-${records.slice(0, 12).length - i}`,
    consumption: Math.round(r.consumption_kwh || 0),
    peak: Math.round(r.peak_load_kw ?? r.peak_demand_kw ?? (r.consumption_kwh || 0) * 0.35),
  }));

  const getDerivedStatus = (r: ElectricityRecord) => {
    if (r.grid_status) return r.grid_status;
    const peak = r.peak_load_kw ?? r.peak_demand_kw ?? 0;
    if (peak > 450) return 'critical';
    if (peak > 300) return 'stressed';
    return 'stable';
  };

  const columns: Column<ElectricityRecord>[] = [
    { key: 'id', header: 'ID', sortable: true },
    {
      key: 'zone_id',
      header: 'Substation Zone',
      render: (r) => {
        const zone = zones.find((z) => z.id === r.zone_id);
        return <span className="font-semibold text-white">{zone?.name || `Zone ${r.zone_id}`}</span>;
      },
    },
    {
      key: 'consumption_kwh',
      header: 'Consumption',
      sortable: true,
      render: (r) => `${formatNumber(r.consumption_kwh || 0)} kWh`,
    },
    {
      key: 'peak_load_kw',
      header: 'Peak Load',
      render: (r) => `${formatNumber(r.peak_load_kw ?? r.peak_demand_kw ?? 0)} kW`,
    },
    {
      key: 'building_type',
      header: 'Sector Type',
      render: (r) => (
        <span className="capitalize text-gray-300">{r.building_type || 'General'}</span>
      ),
    },
    {
      key: 'cost',
      header: 'Est. Cost',
      render: (r) => (
        <span className="text-emerald-400 font-semibold">${formatNumber(r.cost || 0, 2)}</span>
      ),
    },
    {
      key: 'grid_status',
      header: 'Grid Status',
      render: (r) => {
        const status = getDerivedStatus(r);
        const variant =
          status === 'stable'
            ? 'green'
            : status === 'stressed'
            ? 'yellow'
            : 'red';
        return <Badge variant={variant}>{status.toUpperCase()}</Badge>;
      },
    },
    { key: 'timestamp', header: 'Timestamp', render: (r) => formatDateTime(r.timestamp) },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Smart Electricity Grid & Energy Distribution"
        description="High-voltage substation load management, consumption tracking, and peak demand alerts"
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
              className="flex items-center gap-1.5 rounded-xl bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white shadow-lg shadow-amber-500/20 hover:bg-amber-500"
            >
              <Plus className="h-3.5 w-3.5" />
              Log Meter Reading
            </button>
          </div>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <StatCard
          label="Total Consumption"
          value={totalConsumption > 0 ? formatNumber(totalConsumption / 1000, 1) : '0.0'}
          suffix="MWh"
          icon={Zap}
          color="amber"
          subtitle="Cumulative demand cycle"
        />
        <StatCard
          label="Avg Peak Load"
          value={formatNumber(avgPeak, 1)}
          suffix="kW"
          icon={Activity}
          color="blue"
          subtitle="Substation transformer load"
        />
        <StatCard
          label="Total Grid Cost"
          value={`$${formatNumber(totalCost, 0)}`}
          icon={DollarSign}
          color="green"
          subtitle="Aggregated billing value"
        />
        <StatCard
          label="Active Meters"
          value={records.length}
          icon={BatteryCharging}
          color="cyan"
          subtitle="Smart grid telemetry nodes"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <h3 className="text-base font-bold text-white mb-1">Sector Consumption Breakdown</h3>
          <p className="text-xs text-gray-400 mb-4">Kilowatt-hours delivered by city zone</p>
          <BarChart
            data={zoneComparisonData.length > 0 ? zoneComparisonData : [{ zone: 'No Data', consumption: 0 }]}
            xAxisKey="zone"
            height={240}
            series={[{ dataKey: 'consumption', name: 'kWh', color: '#f59e0b' }]}
          />
        </div>

        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <h3 className="text-base font-bold text-white mb-1">Peak Load vs Consumption</h3>
          <p className="text-xs text-gray-400 mb-4">Recent meter readings comparison</p>
          <AreaChart
            data={timeSeriesData.length > 0 ? timeSeriesData : [{ time: '1', consumption: 0, peak: 0 }]}
            xAxisKey="time"
            height={240}
            series={[
              { dataKey: 'consumption', name: 'Demand (kWh)', color: '#f59e0b' },
              { dataKey: 'peak', name: 'Peak (kW)', color: '#ef4444' },
            ]}
          />
        </div>
      </div>

      <DataTable
        data={records}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No power records logged"
        emptyDescription="Log meter reading to populate substation load telemetry."
      />

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Log Grid Telemetry">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Substation Sector</label>
            <select
              value={zoneId}
              onChange={(e) => setZoneId(Number(e.target.value))}
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            >
              {zones.map((z) => (
                <option key={z.id} value={z.id}>
                  {z.name}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Consumption (kWh)</label>
              <input
                type="number"
                value={consumption}
                onChange={(e) => setConsumption(Number(e.target.value))}
                min={0}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Peak Load (kW)</label>
              <input
                type="number"
                value={peakLoad}
                onChange={(e) => setPeakLoad(Number(e.target.value))}
                min={0}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Building Type</label>
              <select
                value={buildingType}
                onChange={(e) => setBuildingType(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="commercial">Commercial</option>
                <option value="residential">Residential</option>
                <option value="industrial">Industrial</option>
                <option value="municipal">Municipal</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Meter ID</label>
              <input
                type="text"
                value={meterId}
                onChange={(e) => setMeterId(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Cost ($)</label>
              <input
                type="number"
                step="0.01"
                value={cost}
                onChange={(e) => setCost(Number(e.target.value))}
                min={0}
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
              className="rounded-xl bg-amber-600 px-4 py-2 text-xs font-semibold text-white hover:bg-amber-500"
            >
              {submitting ? 'Recording...' : 'Save Telemetry'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
