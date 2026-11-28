import React, { useState, useEffect, useMemo } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { CityMap, MapMarker, ZonePolygon, HeatmapPoint } from '../components/maps/CityMap';
import { getZonesGeoJson, getGisLayers, getHeatmaps, GeoJsonFeatureCollection } from '../services/gisService';
import {
  RefreshCw,
  Layers,
  Flame,
  Activity,
  AlertTriangle,
  Wind,
  CloudRain,
  Zap,
  Droplets,
  Trash2,
  Cpu,
  Eye,
  Info,
  X,
} from 'lucide-react';
import toast from 'react-hot-toast';

export const CityMapPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [zonesGeo, setZonesGeo] = useState<GeoJsonFeatureCollection | null>(null);
  const [layersData, setLayersData] = useState<Record<string, GeoJsonFeatureCollection>>({});
  const [heatmapsData, setHeatmapsData] = useState<Record<string, any[]>>({});

  // Mode & metric
  const [heatmapMode, setHeatmapMode] = useState(false);
  const [heatMetric, setHeatMetric] = useState<'traffic' | 'pollution' | 'emergency'>('traffic');

  // Layer filter toggles
  const [showZones, setShowZones] = useState(true);
  const [showTraffic, setShowTraffic] = useState(true);
  const [showPollution, setShowPollution] = useState(true);
  const [showWeather, setShowWeather] = useState(true);
  const [showIncidents, setShowIncidents] = useState(true);
  const [showSensors, setShowSensors] = useState(true);
  const [showWater, setShowWater] = useState(false);
  const [showElectricity, setShowElectricity] = useState(false);
  const [showWaste, setShowWaste] = useState(false);

  // Selected item modal/card
  const [selectedEntity, setSelectedEntity] = useState<MapMarker | null>(null);

  const loadData = async () => {
    setLoading(true);
    try {
      const [zGeo, lData, hData] = await Promise.all([
        getZonesGeoJson().catch(() => null),
        getGisLayers().catch(() => ({})),
        getHeatmaps().catch(() => ({})),
      ]);
      setZonesGeo(zGeo);
      setLayersData(lData as Record<string, GeoJsonFeatureCollection>);
      setHeatmapsData(hData as Record<string, any[]>);
    } catch {
      toast.error('Failed to load spatial map layers');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Compute polygons from zones GeoJSON
  const zonePolygons = useMemo<ZonePolygon[]>(() => {
    if (!showZones || !zonesGeo?.features) return [];
    return zonesGeo.features.map((f) => {
      // GeoJSON polygon coordinates: [[[lng, lat], [lng, lat], ...]]
      const coords = f.geometry.coordinates[0] || [];
      const positions: [number, number][] = coords.map((c: number[]) => [c[1], c[0]]);
      const health = f.properties.live_status?.health || 'normal';
      const color =
        health === 'critical' ? '#ef4444' : health === 'warning' ? '#f59e0b' : '#3b82f6';

      return {
        id: f.id || f.properties.zone_id,
        name: f.properties.name,
        positions,
        color,
        fillColor: color,
        fillOpacity: 0.18,
        description: f.properties.description,
        population: f.properties.population,
        health,
      };
    });
  }, [zonesGeo, showZones]);

  // Compute markers from all active layers
  const markers = useMemo<MapMarker[]>(() => {
    const list: MapMarker[] = [];

    // Helper to extract point markers
    const addLayerMarkers = (layerKey: string, category: any, defaultColor: string) => {
      const layer = layersData[layerKey];
      if (!layer?.features) return;
      layer.features.forEach((f) => {
        const [lng, lat] = f.geometry.coordinates;
        list.push({
          id: `${layerKey}-${f.properties.id || Math.random()}`,
          latitude: lat,
          longitude: lng,
          title: f.properties.title || `${layerKey.toUpperCase()} Point`,
          description: f.properties.description ||
            (f.properties.congestion_level ? `Flow: ${f.properties.congestion_level.toUpperCase()} | Speed: ${f.properties.avg_speed} km/h` : '') ||
            (f.properties.aqi !== undefined ? `AQI: ${f.properties.aqi} | PM2.5: ${f.properties.pm25} ug/m3` : '') ||
            (f.properties.temperature !== undefined ? `Temp: ${f.properties.temperature}°C | Rain: ${f.properties.rainfall} mm` : '') ||
            (f.properties.consumption_kwh !== undefined ? `Load: ${f.properties.consumption_kwh} kWh | Peak: ${f.properties.peak_load_kw} kW` : '') ||
            (f.properties.tank_level_percent !== undefined ? `Tank Level: ${f.properties.tank_level_percent}% | Turbidity: ${f.properties.turbidity} NTU` : '') ||
            (f.properties.quantity_kg !== undefined ? `Waste: ${f.properties.quantity_kg} kg | Status: ${f.properties.status}` : '') ||
            (f.properties.sensor_type ? `Type: ${f.properties.sensor_type} | ID: ${f.properties.device_id}` : ''),
          category,
          status: f.properties.status || f.properties.congestion_level || f.properties.severity,
          color: f.properties.color || defaultColor,
          metadata: f.properties,
        });
      });
    };

    if (showTraffic) addLayerMarkers('traffic', 'traffic', '#f59e0b');
    if (showPollution) addLayerMarkers('pollution', 'pollution', '#a855f7');
    if (showWeather) addLayerMarkers('weather', 'weather', '#06b6d4');
    if (showIncidents) addLayerMarkers('incidents', 'incident', '#ef4444');
    if (showSensors) addLayerMarkers('sensors', 'sensor', '#10b981');
    if (showWater) addLayerMarkers('water', 'water', '#38bdf8');
    if (showElectricity) addLayerMarkers('electricity', 'energy', '#eab308');
    if (showWaste) addLayerMarkers('waste', 'waste', '#84cc16');

    return list;
  }, [
    layersData,
    showTraffic,
    showPollution,
    showWeather,
    showIncidents,
    showSensors,
    showWater,
    showElectricity,
    showWaste,
  ]);

  // Current active heatmap points
  const activeHeatmapPoints = useMemo<HeatmapPoint[]>(() => {
    const raw = heatmapsData[heatMetric] || [];
    return raw.map((item) => ({
      lat: item.lat,
      lng: item.lng,
      intensity: item.intensity,
      label: item.label,
    }));
  }, [heatmapsData, heatMetric]);

  const toggleAllLayers = (val: boolean) => {
    setShowZones(val);
    setShowTraffic(val);
    setShowPollution(val);
    setShowWeather(val);
    setShowIncidents(val);
    setShowSensors(val);
    setShowWater(val);
    setShowElectricity(val);
    setShowWaste(val);
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Full City GIS Spatial Telemetry & Heatmap Command"
        description="High-definition geospatial overlay of municipal sectors, emergency incidents, environmental stations and IoT mesh telemetry"
        actions={
          <div className="flex items-center gap-2">
            <button
              onClick={() => setHeatmapMode(!heatmapMode)}
              className={`flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold transition-all ${
                heatmapMode
                  ? 'border-rose-500/50 bg-rose-500/20 text-rose-300 shadow-lg shadow-rose-500/20'
                  : 'border-gray-800 bg-gray-900/80 text-gray-300 hover:bg-gray-800'
              }`}
            >
              <Flame className="h-3.5 w-3.5" />
              {heatmapMode ? 'Heatmap: ACTIVE' : 'Heatmap Mode'}
            </button>
            <button
              onClick={loadData}
              className="flex items-center gap-1.5 rounded-xl border border-gray-800 bg-gray-900/80 px-3 py-2 text-xs font-semibold text-gray-300 hover:bg-gray-800"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </div>
        }
      />

      {/* Heatmap Metric Selector (Only visible in heatmap mode) */}
      {heatmapMode && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-500/30 bg-rose-950/20 p-3 backdrop-blur-sm">
          <span className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-rose-400 pl-2">
            <Flame className="h-4 w-4 text-rose-500" />
            Heatmap Intensity Metric:
          </span>
          <div className="flex items-center gap-2">
            {[
              { id: 'traffic', label: 'Traffic Bottlenecks' },
              { id: 'pollution', label: 'Air Pollution (AQI)' },
              { id: 'emergency', label: 'Emergency Hotspots' },
            ].map((m) => (
              <button
                key={m.id}
                onClick={() => setHeatMetric(m.id as any)}
                className={`rounded-xl px-3 py-1.5 text-xs font-medium transition-colors ${
                  heatMetric === m.id
                    ? 'bg-rose-600 text-white shadow-md shadow-rose-600/30 font-bold'
                    : 'bg-gray-900/80 text-gray-300 hover:bg-gray-800'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Layer Filter Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-gray-800 bg-gray-900/80 p-3 backdrop-blur-sm">
        <div className="flex flex-wrap items-center gap-2">
          <span className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-gray-400 pl-2 pr-2">
            <Layers className="h-4 w-4 text-blue-500" />
            Layers:
          </span>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showZones}
              onChange={(e) => setShowZones(e.target.checked)}
              className="rounded text-blue-500 focus:ring-blue-500"
            />
            <span className="text-blue-400">Zones (8)</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showTraffic}
              onChange={(e) => setShowTraffic(e.target.checked)}
              className="rounded text-amber-500 focus:ring-amber-500"
            />
            <Activity className="h-3 w-3 text-amber-400" />
            <span>Traffic</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showPollution}
              onChange={(e) => setShowPollution(e.target.checked)}
              className="rounded text-purple-500 focus:ring-purple-500"
            />
            <Wind className="h-3 w-3 text-purple-400" />
            <span>AQI/Pollution</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showWeather}
              onChange={(e) => setShowWeather(e.target.checked)}
              className="rounded text-cyan-500 focus:ring-cyan-500"
            />
            <CloudRain className="h-3 w-3 text-cyan-400" />
            <span>Weather</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showIncidents}
              onChange={(e) => setShowIncidents(e.target.checked)}
              className="rounded text-rose-500 focus:ring-rose-500"
            />
            <AlertTriangle className="h-3 w-3 text-rose-400" />
            <span>Incidents</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showSensors}
              onChange={(e) => setShowSensors(e.target.checked)}
              className="rounded text-emerald-500 focus:ring-emerald-500"
            />
            <Cpu className="h-3 w-3 text-emerald-400" />
            <span>Sensors</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showWater}
              onChange={(e) => setShowWater(e.target.checked)}
              className="rounded text-sky-500 focus:ring-sky-500"
            />
            <Droplets className="h-3 w-3 text-sky-400" />
            <span>Water</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showElectricity}
              onChange={(e) => setShowElectricity(e.target.checked)}
              className="rounded text-yellow-500 focus:ring-yellow-500"
            />
            <Zap className="h-3 w-3 text-yellow-400" />
            <span>Power</span>
          </label>

          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-gray-800 bg-gray-800/40 text-xs font-medium text-gray-200 cursor-pointer hover:border-gray-700">
            <input
              type="checkbox"
              checked={showWaste}
              onChange={(e) => setShowWaste(e.target.checked)}
              className="rounded text-lime-500 focus:ring-lime-500"
            />
            <Trash2 className="h-3 w-3 text-lime-400" />
            <span>Waste</span>
          </label>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => toggleAllLayers(true)}
            className="text-[11px] font-semibold text-blue-400 hover:text-blue-300"
          >
            All
          </button>
          <span className="text-gray-600">|</span>
          <button
            onClick={() => toggleAllLayers(false)}
            className="text-[11px] font-semibold text-gray-400 hover:text-gray-300"
          >
            None
          </button>
        </div>
      </div>

      {/* Main Spatial Map View */}
      <div className="relative">
        <CityMap
          markers={markers}
          polygons={zonePolygons}
          heatmapPoints={activeHeatmapPoints}
          heatmapMode={heatmapMode}
          height="620px"
          onMarkerClick={(m) => setSelectedEntity(m)}
        />

        {/* Selected Entity Float Card */}
        {selectedEntity && (
          <div className="absolute bottom-4 left-4 z-[1000] w-80 rounded-2xl border border-gray-700 bg-gray-900/95 p-4 shadow-2xl backdrop-blur-md">
            <div className="flex items-start justify-between">
              <div>
                <span className="text-[10px] uppercase font-bold tracking-wider text-blue-400">
                  {selectedEntity.category || 'Spatial Entity'}
                </span>
                <h4 className="text-sm font-bold text-white mt-0.5">{selectedEntity.title}</h4>
              </div>
              <button
                onClick={() => setSelectedEntity(null)}
                className="rounded-lg p-1 text-gray-400 hover:bg-gray-800 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="text-xs text-gray-300 mt-2 leading-relaxed">{selectedEntity.description}</p>
            {selectedEntity.status && (
              <div className="mt-3 flex items-center gap-2">
                <span className="text-[10px] text-gray-400 uppercase font-semibold">Live Status:</span>
                <span className="rounded-lg bg-gray-800 px-2 py-0.5 text-[11px] font-bold text-emerald-400">
                  {selectedEntity.status.toUpperCase()}
                </span>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Spatial Telemetry Quick Summary Footer */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="rounded-2xl border border-gray-800 bg-gray-900/60 p-3.5">
          <div className="text-[11px] font-semibold uppercase text-gray-400">Municipal Sectors</div>
          <div className="text-lg font-bold text-blue-400 mt-1">{zonesGeo?.features?.length || 8} Zones</div>
          <div className="text-[11px] text-gray-500 mt-0.5">Boundaries & centroids active</div>
        </div>
        <div className="rounded-2xl border border-gray-800 bg-gray-900/60 p-3.5">
          <div className="text-[11px] font-semibold uppercase text-gray-400">Active Sensors Mapped</div>
          <div className="text-lg font-bold text-emerald-400 mt-1">{layersData.sensors?.features?.length || 73} Devices</div>
          <div className="text-[11px] text-gray-500 mt-0.5">Real-time edge telemetry</div>
        </div>
        <div className="rounded-2xl border border-gray-800 bg-gray-900/60 p-3.5">
          <div className="text-[11px] font-semibold uppercase text-gray-400">Active Incidents</div>
          <div className="text-lg font-bold text-rose-400 mt-1">{layersData.incidents?.features?.length || 0} Events</div>
          <div className="text-[11px] text-gray-500 mt-0.5">Emergency units dispatched</div>
        </div>
        <div className="rounded-2xl border border-gray-800 bg-gray-900/60 p-3.5">
          <div className="text-[11px] font-semibold uppercase text-gray-400">Total Spatial Markers</div>
          <div className="text-lg font-bold text-amber-400 mt-1">{markers.length} Points</div>
          <div className="text-[11px] text-gray-500 mt-0.5">Across {heatmapMode ? 'Heatmap' : '9 Subsystems'}</div>
        </div>
      </div>
    </div>
  );
};
