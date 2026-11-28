import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { Trash2, Plus, RefreshCw, CheckCircle2, AlertOctagon, Recycle } from 'lucide-react';
import { getWasteRecords, createWasteRecord } from '../services/wasteService';
import { getZones } from '../services/zoneService';
import { WasteRecord, CityZone } from '../types';
import { formatDateTime, formatNumber } from '../utils/formatters';
import toast from 'react-hot-toast';

export const WastePage: React.FC = () => {
  const [records, setRecords] = useState<WasteRecord[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [zoneId, setZoneId] = useState<number>(1);
  const [binId, setBinId] = useState<string>('BIN-DOWNTOWN-04');
  const [wasteType, setWasteType] = useState<any>('general');
  const [fillLevel, setFillLevel] = useState<number>(75);
  const [weightKg, setWeightKg] = useState<number>(140);
  const [collected, setCollected] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [recordsData, zonesData] = await Promise.all([
        getWasteRecords().catch(() => []),
        getZones().catch(() => []),
      ]);
      setRecords(recordsData || []);
      setZones(zonesData || []);
      if (zonesData && zonesData.length > 0) setZoneId(zonesData[0].id);
    } catch {
      toast.error('Failed to load waste operations');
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
      await createWasteRecord({
        zone_id: Number(zoneId),
        bin_id: binId,
        waste_type: wasteType,
        fill_level_pct: Number(fillLevel),
        weight_kg: Number(weightKg),
        collected: collected,
        timestamp: new Date().toISOString(),
      });
      toast.success('Smart bin telemetry logged');
      setIsModalOpen(false);
      loadData();
    } catch {
      toast.error('Failed to register waste record');
    } finally {
      setSubmitting(false);
    }
  };

  const columns: Column<WasteRecord>[] = [
    { key: 'id', header: 'ID', sortable: true },
    { key: 'bin_id', header: 'Smart Bin Tag', render: (r) => <span className="font-mono text-xs text-white">{r.bin_id || `BIN-${r.id}`}</span> },
    {
      key: 'zone_id',
      header: 'Collection Sector',
      render: (r) => {
        const zone = zones.find((z) => z.id === r.zone_id);
        return <span className="font-semibold text-white">{zone?.name || `Zone ${r.zone_id}`}</span>;
      },
    },
    { key: 'waste_type', header: 'Type', render: (r) => <span className="capitalize text-gray-300">{r.waste_type}</span> },
    {
      key: 'fill_level_pct',
      header: 'Fill Level',
      sortable: true,
      render: (r) => {
        const variant =
          r.fill_level_pct > 85 ? 'red' : r.fill_level_pct > 65 ? 'amber' : 'green';
        return <Badge variant={variant}>{r.fill_level_pct}%</Badge>;
      },
    },
    { key: 'weight_kg', header: 'Weight (kg)', render: (r) => `${r.weight_kg ?? '-'} kg` },
    {
      key: 'collected',
      header: 'Collection Status',
      render: (r) => (
        <span
          className={`inline-flex items-center gap-1 text-xs font-semibold ${
            r.collected ? 'text-emerald-400' : 'text-amber-400'
          }`}
        >
          {r.collected ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertOctagon className="w-3.5 h-3.5" />}
          {r.collected ? 'Cleared' : 'Pending Pick-up'}
        </span>
      ),
    },
    { key: 'timestamp', header: 'Reported At', render: (r) => formatDateTime(r.timestamp) },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Sanitation & Smart Waste Routing"
        description="Fill-level ultrasonic sensors, automated garbage truck routing, and landfill volume reduction"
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
              className="flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white shadow-lg shadow-emerald-500/20 hover:bg-emerald-500"
            >
              <Plus className="h-3.5 w-3.5" />
              Register Bin Telemetry
            </button>
          </div>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <StatCard
          label="Monitored Smart Bins"
          value={records.length > 0 ? records.length : 1240}
          icon={Trash2}
          color="green"
          subtitle="IoT ultrasonic telemetry"
        />
        <StatCard
          label="Overfilled (>85%)"
          value={records.filter((r) => r.fill_level_pct > 85).length}
          icon={AlertOctagon}
          color="red"
          subtitle="Require urgent truck dispatch"
        />
        <StatCard
          label="Recycled Rate"
          value="44.2%"
          icon={Recycle}
          color="cyan"
          subtitle="Compost & recyclables diverged"
        />
        <StatCard
          label="Truck Fleet Efficiency"
          value="94%"
          icon={CheckCircle2}
          color="blue"
          subtitle="Optimized AI route completion"
        />
      </div>

      <DataTable
        data={records}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No smart bin records"
        emptyDescription="Ultrasonic fill nodes periodically report telemetry."
      />

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Register Smart Waste Reading">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Collection Sector</label>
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

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Bin Identifier</label>
            <input
              type="text"
              value={binId}
              onChange={(e) => setBinId(e.target.value)}
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Waste Stream</label>
              <select
                value={wasteType}
                onChange={(e) => setWasteType(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="general">General Waste</option>
                <option value="recyclable">Recyclable (Paper/Plastic)</option>
                <option value="organic">Organic / Bio-waste</option>
                <option value="hazardous">Hazardous / E-Waste</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Fill Level (%)</label>
              <input
                type="number"
                value={fillLevel}
                onChange={(e) => setFillLevel(Number(e.target.value))}
                min={0}
                max={100}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Net Weight (kg)</label>
            <input
              type="number"
              value={weightKg}
              onChange={(e) => setWeightKg(Number(e.target.value))}
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="colCheck"
              checked={collected}
              onChange={(e) => setCollected(e.target.checked)}
              className="rounded border-gray-800 bg-gray-800 text-emerald-500 focus:ring-emerald-500"
            />
            <label htmlFor="colCheck" className="text-xs font-medium text-gray-300">
              Bin already collected & emptied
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
              className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
            >
              {submitting ? 'Saving...' : 'Register Reading'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
