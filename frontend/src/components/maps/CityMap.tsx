import React from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polygon, CircleMarker } from 'react-leaflet';
import L from 'leaflet';
import { useTheme } from '../../contexts/ThemeContext';
import { DEFAULT_CITY_COORDINATES } from '../../utils/constants';

// Fix leaflet default marker icons in React
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Custom colored markers
const createColoredIcon = (color: string) => {
  return L.divIcon({
    className: 'custom-map-pin',
    html: `<div style="background-color: ${color}; width: 14px; height: 14px; border-radius: 50%; border: 2px solid white; box-shadow: 0 0 10px ${color};"></div>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
  });
};

export interface MapMarker {
  id: string | number;
  latitude: number;
  longitude: number;
  title: string;
  description?: string;
  category?: 'zone' | 'sensor' | 'incident' | 'traffic' | 'water' | 'energy' | 'pollution' | 'weather' | 'waste';
  status?: string;
  color?: string;
  metadata?: Record<string, any>;
}

export interface ZonePolygon {
  id: string | number;
  name: string;
  positions: [number, number][]; // [lat, lng]
  color?: string;
  fillColor?: string;
  fillOpacity?: number;
  description?: string;
  population?: number;
  health?: string;
}

export interface HeatmapPoint {
  lat: number;
  lng: number;
  intensity: number; // 0.0 to 1.0
  label?: string;
}

interface CityMapProps {
  markers?: MapMarker[];
  polygons?: ZonePolygon[];
  heatmapPoints?: HeatmapPoint[];
  heatmapMode?: boolean;
  center?: [number, number];
  zoom?: number;
  height?: string | number;
  className?: string;
  onMarkerClick?: (marker: MapMarker) => void;
}

export const CityMap: React.FC<CityMapProps> = ({
  markers = [],
  polygons = [],
  heatmapPoints = [],
  heatmapMode = false,
  center = DEFAULT_CITY_COORDINATES,
  zoom = 12,
  height = '400px',
  className = '',
  onMarkerClick,
}) => {
  const { theme } = useTheme();

  // Dark mode map tiles vs Light mode tiles
  const tileUrl =
    theme === 'dark'
      ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
      : 'https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png';

  const attribution =
    '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>';

  const getHeatColor = (intensity: number) => {
    if (intensity >= 0.8) return '#ef4444'; // Red
    if (intensity >= 0.5) return '#f97316'; // Orange
    if (intensity >= 0.3) return '#eab308'; // Yellow
    return '#10b981'; // Green
  };

  return (
    <div
      className={`relative w-full overflow-hidden rounded-2xl border border-gray-800 shadow-xl ${className}`}
      style={{ height }}
    >
      <MapContainer
        center={center}
        zoom={zoom}
        style={{ width: '100%', height: '100%', background: '#111827' }}
        scrollWheelZoom={false}
      >
        <TileLayer url={tileUrl} attribution={attribution} />

        {/* Zone Polygons */}
        {polygons.map((poly) => (
          <Polygon
            key={`poly-${poly.id}`}
            positions={poly.positions}
            pathOptions={{
              color: poly.color || '#3b82f6',
              weight: 2,
              fillColor: poly.fillColor || poly.color || '#3b82f6',
              fillOpacity: poly.fillOpacity ?? 0.15,
            }}
          >
            <Popup>
              <div className="p-1 text-gray-900">
                <h4 className="font-bold text-sm leading-tight text-blue-700">{poly.name}</h4>
                {poly.description && <p className="text-xs text-gray-600 mt-1">{poly.description}</p>}
                {poly.population && (
                  <p className="text-xs text-gray-700 mt-1 font-medium">
                    Population: {poly.population.toLocaleString()}
                  </p>
                )}
                {poly.health && (
                  <span
                    className={`inline-block mt-2 px-2 py-0.5 text-[10px] font-bold uppercase rounded ${
                      poly.health === 'critical'
                        ? 'bg-rose-100 text-rose-700'
                        : poly.health === 'warning'
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-emerald-100 text-emerald-700'
                    }`}
                  >
                    Health: {poly.health}
                  </span>
                )}
              </div>
            </Popup>
          </Polygon>
        ))}

        {/* Heatmap Mode Circles */}
        {heatmapMode &&
          heatmapPoints.map((hp, idx) => {
            const color = getHeatColor(hp.intensity);
            return (
              <CircleMarker
                key={`heat-${idx}`}
                center={[hp.lat, hp.lng]}
                radius={16 + hp.intensity * 20}
                pathOptions={{
                  color,
                  fillColor: color,
                  fillOpacity: 0.35 + hp.intensity * 0.45,
                  weight: 1,
                }}
              >
                {hp.label && (
                  <Popup>
                    <div className="p-1 text-gray-900">
                      <p className="text-xs font-bold">{hp.label}</p>
                      <p className="text-[11px] text-gray-600">
                        Heat Intensity: {(hp.intensity * 100).toFixed(0)}%
                      </p>
                    </div>
                  </Popup>
                )}
              </CircleMarker>
            );
          })}

        {/* Normal Mode Markers */}
        {!heatmapMode &&
          markers.map((m) => {
            const markerColor =
              m.color ||
              (m.category === 'incident'
                ? '#ef4444'
                : m.category === 'sensor'
                ? '#10b981'
                : m.category === 'traffic'
                ? '#f59e0b'
                : m.category === 'pollution'
                ? '#a855f7'
                : m.category === 'water'
                ? '#06b6d4'
                : m.category === 'energy'
                ? '#eab308'
                : '#3b82f6');

            return (
              <Marker
                key={m.id}
                position={[m.latitude, m.longitude]}
                icon={createColoredIcon(markerColor)}
                eventHandlers={{
                  click: () => onMarkerClick && onMarkerClick(m),
                }}
              >
                <Popup>
                  <div className="p-1.5 text-gray-900 max-w-xs">
                    <div className="flex items-center justify-between gap-2">
                      <h4 className="font-bold text-sm leading-tight text-gray-900">{m.title}</h4>
                      {m.category && (
                        <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">
                          {m.category}
                        </span>
                      )}
                    </div>
                    {m.description && <p className="text-xs text-gray-600 mt-1.5">{m.description}</p>}
                    {m.status && (
                      <span className="inline-block mt-2 px-2 py-0.5 text-[10px] font-semibold uppercase rounded bg-gray-200 text-gray-800">
                        {m.status}
                      </span>
                    )}
                  </div>
                </Popup>
              </Marker>
            );
          })}
      </MapContainer>
    </div>
  );
};
