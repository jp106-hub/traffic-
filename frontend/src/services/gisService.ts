import api from './api';

export interface GeoJsonFeature {
  type: 'Feature';
  id?: number | string;
  geometry: {
    type: 'Point' | 'Polygon' | 'MultiPolygon';
    coordinates: any;
  };
  properties: Record<string, any>;
}

export interface GeoJsonFeatureCollection {
  type: 'FeatureCollection';
  features: GeoJsonFeature[];
}

export const getZonesGeoJson = async (): Promise<GeoJsonFeatureCollection> => {
  const response = await api.get<GeoJsonFeatureCollection>('/gis/zones-geojson');
  return response.data;
};

export const getGisLayers = async (layer?: string): Promise<Record<string, GeoJsonFeatureCollection> | GeoJsonFeatureCollection> => {
  const response = await api.get('/gis/layers', {
    params: layer ? { layer } : undefined,
  });
  return response.data;
};

export const getNearbyEntities = async (lat: number, lng: number, radiusKm: number = 5.0) => {
  const response = await api.get('/gis/nearby', {
    params: { lat, lng, radius_km: radiusKm },
  });
  return response.data;
};

export const getHeatmaps = async (metric?: string) => {
  const response = await api.get('/gis/heatmaps', {
    params: metric ? { metric } : undefined,
  });
  return response.data;
};
