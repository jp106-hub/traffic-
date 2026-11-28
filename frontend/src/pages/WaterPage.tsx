import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { GaugeChart } from '../components/charts/GaugeChart';
import { Droplets, Plus, RefreshCw, ShieldAlert, Waves, CheckCircle } from 'lucide-react';
import { getWaterRecords, createWaterRecord } from '../services/waterService';
import { getZones } from '../services/zoneService';
import { WaterRecord, CityZone } from '../types';
import { formatDateTime, formatNumber } from '../utils/formatters';
import toast from 'react-hot-toast';

export const WaterPage: React.FC = () => {
  const [records, setRecords] = useState<WaterRecord[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [zoneId, setZoneId] = useState<number>(1);
  const [consumption, setConsumption] = useState<number>(450000);
  const [reservoirPct, setReservoirPct] = useState<number>(82);
  const [pressure, setPressure] = useState<number>(4.2);
  const [ph, setPh] = useState<number>(7.3);
  const [contaminationAlert, setContaminationAlert] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [recordsData, zonesData] = await Promise.all([
        getWaterRecords().catch(() => []),
        getZones().catch(() => []),
      ]);
      setRecords(recordsData || []);
      setZones(zonesData || []);
      if (zonesData && zonesData.length > 0) setZoneId(zonesData[0].id);
    } catch {
      toast.error('Failed to load municipal water telemetry');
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
      await createWaterRecord({
        zone_id: Number(zoneId),
        consumption_liters: Number(consumption),
        reservoir_level_pct: Number(reservoirPct),
        water_pressure_bar: Number(pressure),
        quality_ph: Number(ph),
        contamination_alert: contaminationAlert,
        timestamp: new Date().toISOString(),
      });
      toast.success('Water network telemetry recorded');
      setIsModalOpen(false);
      loadData();
    } catch {
      toast.error('Failed to record water metrics');
    } finally {
      setSubmitting(false);
    }
  };

  const avgReservoir =
    records.length > 0
      ? Math.round(records.reduce((acc, r) => acc + r.reservoir_level_pct, 0) / records.length)
      : 84;

  const columns: Column<WaterRecord>[] = [
    { key: 'id', header: 'ID', sortable: true },
    {
      key: 'zone_id',
      header: 'Aqueduct Sector',
      render: (r) => {
        const zone = zones.find((z) => z.id === r.zone_id);
        return <span className="font-semibold text-white">{zone?.name || `Zone ${r.zone_id}`}</span>;
      },
    },
    { key: 'consumption_liters', header: 'Volume (Liters)', sortable: true, render: (r) => `${formatNumber(r.consumption_liters)} L` },
    { key: 'reservoir_level_pct', header: 'Reservoir Level', sortable: true, render: (r) => `${r.reservoir_level_pct}%` },
    { key: 'water_pressure_bar', header: 'Pressure', render: (r) => `${r.water_pressure_bar ?? 4.2} bar` },
    { key: 'quality_ph', header: 'pH Quality', render: (r) => <span className="text-cyan-400 font-semibold">{r.quality_ph ?? 7.2} pH</span> },
    {
      key: 'contamination_alert',
      header: 'Potability',
      render: (r) => {
        return r.contamination_alert ? (
          <Badge variant="red">ALERT DETECTED</Badge>
        ) : (
          <Badge variant="green">POTABLE / SAFE</Badge>
        );
      },
    },
    { key: 'timestamp', header: 'Timestamp', render: (r) => formatDateTime(r.timestamp) },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Aqueduct, Reservoir & Water Purity Management"
        description="Potable water distribution, reservoir pressure monitoring, and contamination alerts"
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
              className="flex items-center gap-1.5 rounded-xl bg-cyan-600 px-3.5 py-2 text-xs font-semibold text-white shadow-lg shadow-cyan-500/20 hover:bg-cyan-500"
            >
              <Plus className="h-3.5 w-3.5" />
              Log Water Record
            </button>
          </div>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-6 backdrop-blur-sm flex flex-col items-center justify-center text-center">
          <h3 className="text-sm font-semibold text-gray-300 mb-3 uppercase tracking-wider">
            Reservoir Capacity Gauge
          </h3>
          <GaugeChart value={avgReservoir} min={0} max={100} unit="%" label="Aggregate Fill Level" color="#06b6d4" />
          <p className="text-xs text-gray-400 mt-2">Hydrological reserve safe for 45+ days</p>
        </div>

        <div className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <StatCard
            label="Total Daily Delivery"
            value="1.82M"
            suffix="L"
            icon={Droplets}
            color="cyan"
            subtitle="Municipal consumption"
          />
          <StatCard
            label="Pipeline Pressure"
            value="4.1 bar"
            icon={Waves}
            color="blue"
            subtitle="Leak detection normal"
          />
          <StatCard
            label="Average Water pH"
            value="7.3"
            icon={CheckCircle}
            color="green"
            subtitle="Optimum alkalinity standard"
          />
          <StatCard
            label="Contamination Threats"
            value={records.filter((r) => r.contamination_alert).length}
            icon={ShieldAlert}
            color="red"
            subtitle="Chemical sensor flags"
          />
        </div>
      </div>

      <DataTable
        data={records}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No water pipeline records"
        emptyDescription="Sensor telemetry will appear here or log a manual measurement."
      />

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Log Water Pipeline Telemetry">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Aqueduct Sector</label>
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
              <label className="block text-xs font-semibold text-gray-300 mb-1">Consumption (Liters)</label>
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
              <label className="block text-xs font-semibold text-gray-300 mb-1">Reservoir Level (%)</label>
              <input
                type="number"
                value={reservoirPct}
                onChange={(e) => setReservoirPct(Number(e.target.value))}
                min={0}
                max={100}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Pipeline Pressure (bar)</label>
              <input
                type="number"
                step="0.1"
                value={pressure}
                onChange={(e) => setPressure(Number(e.target.value))}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">pH Level (0-14)</label>
              <input
                type="number"
                step="0.1"
                value={ph}
                onChange={(e) => setPh(Number(e.target.value))}
                min={0}
                max={14}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="contamCheck"
              checked={contaminationAlert}
              onChange={(e) => setContaminationAlert(e.target.checked)}
              className="rounded border-gray-800 bg-gray-800 text-rose-500 focus:ring-rose-500"
            />
            <label htmlFor="contamCheck" className="text-xs font-medium text-gray-300">
              Flag as Contamination Warning
            </label>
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
              className="rounded-xl bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-500"
            >
              {submitting ? 'Submitting...' : 'Commit Water Record'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
