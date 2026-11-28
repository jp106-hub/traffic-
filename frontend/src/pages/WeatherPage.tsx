import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { Modal } from '../components/common/Modal';
import { LineChart } from '../components/charts/LineChart';
import { CloudSun, Droplets, Wind, Thermometer, Plus, RefreshCw, Compass } from 'lucide-react';
import { getWeatherRecords, getCurrentWeather, createWeatherRecord } from '../services/weatherService';
import { getZones } from '../services/zoneService';
import { WeatherRecord, CityZone } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const WeatherPage: React.FC = () => {
  const [records, setRecords] = useState<WeatherRecord[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [currentWeather, setCurrentWeather] = useState<WeatherRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [zoneId, setZoneId] = useState<number>(1);
  const [temp, setTemp] = useState<number>(22.5);
  const [humidity, setHumidity] = useState<number>(60);
  const [windSpeed, setWindSpeed] = useState<number>(14.0);
  const [rainfall, setRainfall] = useState<number>(0);
  const [condition, setCondition] = useState<string>('Partly Cloudy');
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [recordsData, curData, zonesData] = await Promise.all([
        getWeatherRecords().catch(() => []),
        getCurrentWeather().catch(() => null),
        getZones().catch(() => []),
      ]);
      setRecords(recordsData || []);
      setCurrentWeather(curData);
      setZones(zonesData || []);
      if (zonesData && zonesData.length > 0) setZoneId(zonesData[0].id);
    } catch {
      toast.error('Failed to load meteorological data');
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
      await createWeatherRecord({
        zone_id: Number(zoneId),
        temperature: Number(temp),
        humidity: Number(humidity),
        wind_speed: Number(windSpeed),
        rainfall: Number(rainfall),
        condition,
        timestamp: new Date().toISOString(),
      });
      toast.success('Meteorological observation recorded');
      setIsModalOpen(false);
      loadData();
    } catch {
      toast.error('Failed to log weather');
    } finally {
      setSubmitting(false);
    }
  };

  const chartData = records.slice(0, 8).reverse().map((r, i) => ({
    time: formatDateTime(r.timestamp) || `T-${i}`,
    temp: r.temperature,
    humidity: r.humidity,
    wind: r.wind_speed,
  }));

  const columns: Column<WeatherRecord>[] = [
    { key: 'id', header: 'ID', sortable: true },
    {
      key: 'zone_id',
      header: 'Sector',
      render: (r) => {
        const zone = zones.find((z) => z.id === r.zone_id);
        return <span className="font-semibold text-white">{zone?.name || `Zone ${r.zone_id}`}</span>;
      },
    },
    { key: 'temperature', header: 'Temp (°C)', sortable: true, render: (r) => `${r.temperature}°C` },
    { key: 'humidity', header: 'Humidity (%)', sortable: true, render: (r) => `${r.humidity}%` },
    { key: 'wind_speed', header: 'Wind Speed', render: (r) => `${r.wind_speed} km/h` },
    { key: 'rainfall', header: 'Rainfall (mm)', render: (r) => `${r.rainfall} mm` },
    { key: 'condition', header: 'Condition', render: (r) => <span className="text-blue-400">{r.condition}</span> },
    { key: 'timestamp', header: 'Observation Time', render: (r) => formatDateTime(r.timestamp) },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Meteorological Telemetry & Forecasts"
        description="Atmospheric temperature, barometric pressure, precipitation and radar forecasts"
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
              Log Weather Observation
            </button>
          </div>
        }
      />

      {/* Current Weather Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wider text-gray-400">Current Temperature</p>
              <h3 className="text-3xl font-bold text-white mt-1">
                {currentWeather?.temperature ?? 22.4}°C
              </h3>
            </div>
            <div className="p-3 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
              <Thermometer className="w-6 h-6" />
            </div>
          </div>
          <p className="text-xs text-gray-400 mt-3">{currentWeather?.condition || 'Partly Cloudy'}</p>
        </div>

        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wider text-gray-400">Relative Humidity</p>
              <h3 className="text-3xl font-bold text-white mt-1">{currentWeather?.humidity ?? 58}%</h3>
            </div>
            <div className="p-3 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
              <Droplets className="w-6 h-6" />
            </div>
          </div>
          <p className="text-xs text-gray-400 mt-3">Dew point: 13.8°C</p>
        </div>

        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wider text-gray-400">Wind Velocity</p>
              <h3 className="text-3xl font-bold text-white mt-1">
                {currentWeather?.wind_speed ?? 12.5} <span className="text-sm font-normal">km/h</span>
              </h3>
            </div>
            <div className="p-3 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20">
              <Wind className="w-6 h-6" />
            </div>
          </div>
          <p className="text-xs text-gray-400 mt-3">Direction: NW @ 310°</p>
        </div>

        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wider text-gray-400">Precipitation Accumulation</p>
              <h3 className="text-3xl font-bold text-white mt-1">
                {currentWeather?.rainfall ?? 0} <span className="text-sm font-normal">mm</span>
              </h3>
            </div>
            <div className="p-3 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
              <CloudSun className="w-6 h-6" />
            </div>
          </div>
          <p className="text-xs text-emerald-400 mt-3">0% Flood Threat</p>
        </div>
      </div>

      {/* Historical Weather Chart */}
      {chartData.length > 0 && (
        <div className="rounded-2xl border border-gray-800 bg-gray-900/70 p-5 backdrop-blur-sm">
          <h3 className="text-base font-bold text-white mb-1">Temperature & Humidity Trends</h3>
          <p className="text-xs text-gray-400 mb-4">Hourly fluctuations captured across stations</p>
          <LineChart
            data={chartData}
            xAxisKey="time"
            height={240}
            series={[
              { dataKey: 'temp', name: 'Temp (°C)', color: '#f59e0b' },
              { dataKey: 'humidity', name: 'Humidity (%)', color: '#06b6d4' },
            ]}
          />
        </div>
      )}

      {/* Observation Table */}
      <DataTable
        data={records}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No weather observations logged"
        emptyDescription="Sensor telemetry will log meteorological updates or click Log Observation."
      />

      {/* Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Log Weather Observation">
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
                  {z.name}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Temperature (°C)</label>
              <input
                type="number"
                step="0.1"
                value={temp}
                onChange={(e) => setTemp(Number(e.target.value))}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Humidity (%)</label>
              <input
                type="number"
                value={humidity}
                onChange={(e) => setHumidity(Number(e.target.value))}
                min={0}
                max={100}
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Wind Speed (km/h)</label>
              <input
                type="number"
                step="0.1"
                value={windSpeed}
                onChange={(e) => setWindSpeed(Number(e.target.value))}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Rainfall (mm)</label>
              <input
                type="number"
                step="0.1"
                value={rainfall}
                onChange={(e) => setRainfall(Number(e.target.value))}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Atmospheric Condition</label>
            <input
              type="text"
              value={condition}
              onChange={(e) => setCondition(e.target.value)}
              placeholder="Clear, Overcast, Thunderstorm, Fog"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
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
              {submitting ? 'Logging...' : 'Save Observation'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
