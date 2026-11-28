import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { SearchInput } from '../components/common/SearchInput';
import {
  Cpu,
  Plus,
  RefreshCw,
  Battery,
  Radio,
  AlertTriangle,
  Play,
  Square,
  Zap,
  Activity,
  CheckCircle,
} from 'lucide-react';
import {
  getSensors,
  createSensor,
  getSimulatorStatus,
  startSimulator,
  stopSimulator,
  tickSimulator,
  SimulatorStatus,
} from '../services/sensorService';
import { getZones } from '../services/zoneService';
import { SensorDevice, CityZone } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const SensorsPage: React.FC = () => {
  const [sensors, setSensors] = useState<SensorDevice[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Simulator State
  const [simStatus, setSimStatus] = useState<SimulatorStatus | null>(null);
  const [simLoading, setSimLoading] = useState(false);

  // Form State
  const [deviceId, setDeviceId] = useState('');
  const [name, setName] = useState('');
  const [sensorType, setSensorType] = useState('traffic');
  const [zoneId, setZoneId] = useState<number>(1);
  const [status, setStatus] = useState<'online' | 'offline' | 'maintenance'>('online');
  const [batteryLevel, setBatteryLevel] = useState<number>(95);
  const [submitting, setSubmitting] = useState(false);

  const loadSimulatorStatus = async () => {
    try {
      const data = await getSimulatorStatus();
      setSimStatus(data);
    } catch {
      // ignore
    }
  };

  const loadData = async () => {
    setLoading(true);
    try {
      const [sData, zData] = await Promise.all([
        getSensors().catch(() => []),
        getZones().catch(() => []),
      ]);
      setSensors(sData || []);
      setZones(zData || []);
      if (zData && zData.length > 0) setZoneId(zData[0].id);
      await loadSimulatorStatus();
    } catch {
      toast.error('Failed to load sensor array');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // Refresh simulator status periodically
    const interval = setInterval(loadSimulatorStatus, 8000);
    return () => clearInterval(interval);
  }, []);

  const handleStartSim = async () => {
    setSimLoading(true);
    try {
      const res = await startSimulator(10);
      setSimStatus(res.status);
      toast.success('IoT Simulation engine started (10s interval)');
    } catch {
      toast.error('Failed to start simulator');
    } finally {
      setSimLoading(false);
    }
  };

  const handleStopSim = async () => {
    setSimLoading(true);
    try {
      const res = await stopSimulator();
      setSimStatus(res.status);
      toast.success('IoT Simulation engine stopped');
    } catch {
      toast.error('Failed to stop simulator');
    } finally {
      setSimLoading(false);
    }
  };

  const handleTickSim = async () => {
    setSimLoading(true);
    try {
      const res = await tickSimulator();
      toast.success(`Cycle complete: ${res.readings_created} readings generated across ${res.sensors_simulated} sensors`);
      loadSimulatorStatus();
      loadData();
    } catch {
      toast.error('Failed to trigger simulation tick');
    } finally {
      setSimLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const zone = zones.find((z) => z.id === Number(zoneId));
      await createSensor({
        device_id: deviceId || `DEV-${Date.now().toString().slice(-6)}`,
        name,
        sensor_type: sensorType,
        status,
        zone_id: Number(zoneId),
        latitude: zone?.latitude ?? 40.7128,
        longitude: zone?.longitude ?? -74.006,
        battery_level: Number(batteryLevel),
        installation_date: new Date().toISOString(),
        last_ping: new Date().toISOString(),
      });
      toast.success('IoT Sensor registered on mesh network');
      setIsModalOpen(false);
      setName('');
      setDeviceId('');
      loadData();
    } catch {
      toast.error('Failed to register device');
    } finally {
      setSubmitting(false);
    }
  };

  const filteredSensors = sensors.filter(
    (s) =>
      !search ||
      s.name.toLowerCase().includes(search.toLowerCase()) ||
      s.device_id.toLowerCase().includes(search.toLowerCase()) ||
      s.sensor_type.toLowerCase().includes(search.toLowerCase())
  );

  const columns: Column<SensorDevice>[] = [
    {
      key: 'device_id',
      header: 'Device Tag',
      render: (s) => <span className="font-mono text-xs font-semibold text-white">{s.device_id}</span>,
    },
    { key: 'name', header: 'Device Name', render: (s) => <span className="font-medium text-white">{s.name}</span> },
    {
      key: 'sensor_type',
      header: 'Subsystem Type',
      render: (s) => <span className="capitalize text-gray-300">{s.sensor_type.replace('_', ' ')}</span>,
    },
    {
      key: 'zone_id',
      header: 'Sector',
      render: (s) => {
        const zone = zones.find((z) => z.id === s.zone_id);
        return <span>{zone?.name || `Zone ${s.zone_id || '-'}`}</span>;
      },
    },
    {
      key: 'status',
      header: 'Mesh Status',
      render: (s) => {
        const isOnline = (s.status as string) === 'online' || (s.status as string) === 'active';
        const variant = isOnline ? 'green' : s.status === 'maintenance' ? 'amber' : 'red';
        return <Badge variant={variant}>{s.status.toUpperCase()}</Badge>;
      },
    },
    {
      key: 'battery_level',
      header: 'Power',
      render: (s) => (
        <span className="flex items-center gap-1.5 text-xs text-gray-300">
          <Battery
            className={`h-3.5 w-3.5 ${s.battery_level && s.battery_level < 20 ? 'text-rose-500' : 'text-emerald-400'
              }`}
          />
          {s.battery_level ? `${s.battery_level}%` : 'Mains / Solar'}
        </span>
      ),
    },
    {
      key: 'last_ping',
      header: 'Heartbeat Ping',
      render: (s) => formatDateTime((s as any).last_reading_at || s.last_ping),
    },
  ];

  const isSimRunning = simStatus?.is_running ?? false;

  return (
    <div className="space-y-6">
      <PageHeader
        title="IoT Sensor Hardware & Mesh Management"
        description="Surveillance cameras, environmental particulate monitors, flood ultrasonic probes, and edge telemetry"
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
              Register Device
            </button>
          </div>
        }
      />

      {/* Simulator Control Card */}
      <div className="relative overflow-hidden rounded-2xl border border-blue-500/30 bg-gradient-to-r from-blue-950/40 via-gray-900/90 to-purple-950/40 p-5 shadow-xl backdrop-blur-md">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-600/20 text-blue-400 ring-1 ring-blue-500/40">
              <Zap className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-bold text-white">IoT Telemetry & Sensor Simulator Engine</h3>
                <span
                  className={`flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider ${isSimRunning
                      ? 'bg-emerald-500/20 text-emerald-400 ring-1 ring-emerald-500/40'
                      : 'bg-gray-800 text-gray-400'
                    }`}
                >
                  <span
                    className={`h-2 w-2 rounded-full ${isSimRunning ? 'bg-emerald-400 animate-pulse' : 'bg-gray-500'
                      }`}
                  />
                  {isSimRunning ? 'Simulation Running' : 'Simulation Standby'}
                </span>
              </div>
              <p className="text-xs text-gray-400 mt-1">
                Generates realistic time-series telemetry across traffic, air quality, weather, power grid, water & waste sensors.
              </p>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex flex-wrap items-center gap-2">
            {isSimRunning ? (
              <button
                onClick={handleStopSim}
                disabled={simLoading}
                className="flex items-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-600/20 px-3.5 py-2 text-xs font-bold text-rose-300 hover:bg-rose-600/30 transition-colors"
              >
                <Square className="h-3.5 w-3.5 fill-current" />
                Stop Stream
              </button>
            ) : (
              <button
                onClick={handleStartSim}
                disabled={simLoading}
                className="flex items-center gap-1.5 rounded-xl border border-emerald-500/40 bg-emerald-600/20 px-3.5 py-2 text-xs font-bold text-emerald-300 hover:bg-emerald-600/30 transition-colors"
              >
                <Play className="h-3.5 w-3.5 fill-current" />
                Start Stream (10s)
              </button>
            )}

            <button
              onClick={handleTickSim}
              disabled={simLoading}
              className="flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-bold text-white shadow-lg shadow-blue-600/30 hover:bg-blue-500 transition-all active:scale-95"
            >
              <Activity className={`h-3.5 w-3.5 ${simLoading ? 'animate-spin' : ''}`} />
              Tick Single Cycle
            </button>
          </div>
        </div>

        {/* Live Counters Banner */}
        <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-3 border-t border-gray-800/80 pt-3">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Readings Generated</span>
            <div className="text-lg font-black text-white mt-0.5">
              {simStatus?.readings_generated?.toLocaleString() || 0}
            </div>
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Telemetry Cycles (Ticks)</span>
            <div className="text-lg font-black text-blue-400 mt-0.5">
              {simStatus?.ticks_count?.toLocaleString() || 0}
            </div>
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Stream Interval</span>
            <div className="text-lg font-black text-amber-400 mt-0.5">
              {simStatus?.interval_seconds || 10}s
            </div>
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Last Telemetry Tick</span>
            <div className="text-xs font-mono font-semibold text-gray-300 mt-1">
              {simStatus?.last_tick_at ? formatDateTime(simStatus.last_tick_at) : 'Never'}
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <StatCard
          label="Total IoT Devices"
          value={sensors.length > 0 ? sensors.length : 73}
          icon={Cpu}
          color="blue"
          subtitle="Provisioned hardware"
        />
        <StatCard
          label="Online Nodes"
          value={sensors.filter((s) => (s.status as string) === 'online' || (s.status as string) === 'active').length || sensors.length}
          icon={Radio}
          color="green"
          subtitle="Mesh network live"
        />
        <StatCard
          label="Maintenance / Offline"
          value={sensors.filter((s) => s.status === 'maintenance' || s.status === 'offline').length}
          icon={AlertTriangle}
          color="amber"
          subtitle="Scheduled service"
        />
        <StatCard
          label="Mesh Frequency"
          value="MQTT / LoRaWAN"
          icon={Radio}
          color="purple"
          subtitle="city/+/sensors/#"
        />
      </div>

      <div className="flex justify-between items-center">
        <SearchInput
          value={search}
          onChange={setSearch}
          placeholder="Filter sensor tag, model or type..."
          className="w-80"
        />
      </div>

      <DataTable
        data={filteredSensors}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No IoT devices discovered"
        emptyDescription="Use Register Device to deploy a telemetry node to the city mesh."
      />

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Register IoT Telemetry Sensor">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Device Hardware ID (MAC / Tag)</label>
            <input
              type="text"
              value={deviceId}
              onChange={(e) => setDeviceId(e.target.value)}
              placeholder="CAM-SEC1-088"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Friendly Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Broadway Traffic Surveillance Cam #4"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Sensor Subsystem</label>
              <select
                value={sensorType}
                onChange={(e) => setSensorType(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="traffic">Traffic Flow Camera</option>
                <option value="air_quality">Air Quality (AQI / PM2.5)</option>
                <option value="weather">Weather Station</option>
                <option value="water">Water / Flood Ultrasonic Probe</option>
                <option value="electricity">Power Substation Meter</option>
                <option value="waste">Waste Dumpster Sensor</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">City Sector</label>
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
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Operational State</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as any)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="online">Online / Active</option>
                <option value="offline">Offline / Standby</option>
                <option value="maintenance">Maintenance</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Battery Level (%)</label>
              <input
                type="number"
                value={batteryLevel}
                onChange={(e) => setBatteryLevel(Number(e.target.value))}
                min={0}
                max={100}
                required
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
              {submitting ? 'Registering...' : 'Provision Sensor'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
