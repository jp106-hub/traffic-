import math
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.city import CityZone
from app.models.sensor import SensorDevice
from app.models.emergency import EmergencyIncident, AccidentReport
from app.models.traffic import TrafficRecord
from app.models.environment import PollutionRecord
from app.models.weather import WeatherRecord
from app.models.electricity import ElectricityRecord
from app.models.water import WaterRecord
from app.models.waste import WasteRecord

router = APIRouter(prefix="/gis", tags=["GIS & Spatial Telemetry"])


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance between two points in kilometers."""
    R = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def generate_zone_polygon(lat: float, lng: float, area_sq_km: float = 10.0) -> List[List[float]]:
    """Generates an 8-sided polygon approximating zone boundaries in [lon, lat] GeoJSON format."""
    radius_km = math.sqrt(max(1.0, area_sq_km) / math.pi)
    # Approx 111 km per latitude degree, 85 km per longitude degree around ~40 deg N
    lat_deg = radius_km / 111.0
    lon_deg = radius_km / 85.0

    points = []
    # 8 points with slight jitter for natural boundary feel
    offsets = [
        (0.0, 1.0),
        (0.7, 0.7),
        (1.0, 0.0),
        (0.7, -0.7),
        (0.0, -1.0),
        (-0.7, -0.7),
        (-1.0, 0.0),
        (-0.7, 0.7),
    ]
    for dy, dx in offsets:
        p_lat = round(lat + dy * lat_deg, 6)
        p_lng = round(lng + dx * lon_deg, 6)
        points.append([p_lng, p_lat])

    # Close the polygon loop
    points.append(points[0])
    return points


@router.get("/zones-geojson")
def get_zones_geojson(db: Session = Depends(get_db)):
    """Return GeoJSON FeatureCollection of all 8 city zones with bounding polygons, centroids, population, and live status."""
    zones = db.query(CityZone).all()
    features = []

    for z in zones:
        lat = z.latitude or 40.7128
        lng = z.longitude or -74.0060
        area = z.area_sq_km or 12.0

        # Fetch latest telemetry for this zone to compute live status
        latest_traffic = (
            db.query(TrafficRecord)
            .filter(TrafficRecord.zone_id == z.id)
            .order_by(TrafficRecord.timestamp.desc())
            .first()
        )
        latest_pollution = (
            db.query(PollutionRecord)
            .filter(PollutionRecord.zone_id == z.id)
            .order_by(PollutionRecord.timestamp.desc())
            .first()
        )
        active_incidents = (
            db.query(EmergencyIncident)
            .filter(
                EmergencyIncident.zone_id == z.id,
                EmergencyIncident.status.in_(["reported", "dispatched", "on_scene"]),
            )
            .count()
        )

        status = "normal"
        if active_incidents > 0 or (latest_pollution and latest_pollution.aqi and latest_pollution.aqi > 200):
            status = "critical"
        elif (latest_traffic and latest_traffic.congestion_level in ["high", "severe"]) or (
            latest_pollution and latest_pollution.aqi and latest_pollution.aqi > 150
        ):
            status = "warning"

        polygon_coords = [generate_zone_polygon(lat, lng, area)]

        feature = {
            "type": "Feature",
            "id": z.id,
            "geometry": {
                "type": "Polygon",
                "coordinates": polygon_coords,
            },
            "properties": {
                "zone_id": z.id,
                "name": z.name,
                "code": z.code,
                "description": z.description,
                "area_sq_km": z.area_sq_km,
                "population": z.population,
                "zone_type": z.zone_type,
                "is_active": z.is_active,
                "centroid": [lng, lat],
                "live_status": {
                    "health": status,
                    "active_incidents": active_incidents,
                    "congestion_level": latest_traffic.congestion_level if latest_traffic else "low",
                    "avg_speed": latest_traffic.avg_speed if latest_traffic else 45.0,
                    "aqi": latest_pollution.aqi if latest_pollution else 50.0,
                },
            },
        }
        features.append(feature)

    return {
        "type": "FeatureCollection",
        "features": features,
    }


@router.get("/layers")
def get_gis_layers(
    layer: Optional[str] = Query(None, description="traffic, pollution, weather, incidents, sensors, water, electricity, waste, or all"),
    db: Session = Depends(get_db),
):
    """Return GeoJSON feature layers for: traffic, pollution, weather, incidents, sensors, water, electricity, waste."""
    zones = {z.id: z for z in db.query(CityZone).all()}
    layers_data: Dict[str, Any] = {}

    target_layers = [layer] if layer and layer != "all" else [
        "traffic", "pollution", "weather", "incidents", "sensors", "water", "electricity", "waste"
    ]

    # 1. Traffic Layer
    if "traffic" in target_layers:
        t_records = db.query(TrafficRecord).order_by(TrafficRecord.timestamp.desc()).limit(50).all()
        t_features = []
        for tr in t_records:
            zone = zones.get(tr.zone_id)
            if not zone:
                continue
            lat = (zone.latitude or 40.7128) + ((tr.id % 7) - 3) * 0.002
            lng = (zone.longitude or -74.0060) + ((tr.id % 5) - 2) * 0.002
            t_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": tr.id,
                    "layer": "traffic",
                    "zone_id": tr.zone_id,
                    "zone_name": zone.name,
                    "title": f"Traffic: {zone.name}",
                    "vehicle_count": tr.vehicle_count,
                    "avg_speed": tr.avg_speed,
                    "congestion_level": tr.congestion_level,
                    "road_condition": tr.road_condition,
                    "color": "#ef4444" if tr.congestion_level == "severe" else "#f59e0b" if tr.congestion_level == "high" else "#10b981",
                    "timestamp": tr.timestamp.isoformat() if tr.timestamp else None,
                },
            })
        layers_data["traffic"] = {"type": "FeatureCollection", "features": t_features}

    # 2. Pollution Layer
    if "pollution" in target_layers:
        p_records = db.query(PollutionRecord).order_by(PollutionRecord.timestamp.desc()).limit(50).all()
        p_features = []
        for pr in p_records:
            zone = zones.get(pr.zone_id)
            if not zone:
                continue
            lat = (zone.latitude or 40.7128) + ((pr.id % 4) - 2) * 0.003
            lng = (zone.longitude or -74.0060) + ((pr.id % 6) - 3) * 0.003
            color = "#10b981" if (pr.aqi or 0) <= 50 else "#f59e0b" if (pr.aqi or 0) <= 100 else "#ef4444"
            p_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": pr.id,
                    "layer": "pollution",
                    "zone_id": pr.zone_id,
                    "zone_name": zone.name,
                    "title": f"Air Quality Station: {zone.name}",
                    "aqi": pr.aqi,
                    "pm25": pr.pm25,
                    "pm10": pr.pm10,
                    "co2": pr.co2,
                    "color": color,
                    "timestamp": pr.timestamp.isoformat() if pr.timestamp else None,
                },
            })
        layers_data["pollution"] = {"type": "FeatureCollection", "features": p_features}

    # 3. Weather Layer
    if "weather" in target_layers:
        w_records = db.query(WeatherRecord).order_by(WeatherRecord.timestamp.desc()).limit(30).all()
        w_features = []
        for wr in w_records:
            zone = zones.get(wr.zone_id)
            if not zone:
                continue
            lat = (zone.latitude or 40.7128) + 0.001
            lng = (zone.longitude or -74.0060) + 0.001
            w_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": wr.id,
                    "layer": "weather",
                    "zone_id": wr.zone_id,
                    "zone_name": zone.name,
                    "title": f"Weather Station: {zone.name}",
                    "temperature": wr.temperature,
                    "humidity": wr.humidity,
                    "wind_speed": wr.wind_speed,
                    "rainfall": wr.rainfall,
                    "condition": wr.weather_condition,
                    "color": "#06b6d4",
                    "timestamp": wr.timestamp.isoformat() if wr.timestamp else None,
                },
            })
        layers_data["weather"] = {"type": "FeatureCollection", "features": w_features}

    # 4. Incidents Layer
    if "incidents" in target_layers:
        incidents = db.query(EmergencyIncident).order_by(EmergencyIncident.timestamp.desc()).limit(50).all()
        i_features = []
        for inc in incidents:
            zone = zones.get(inc.zone_id)
            lat = inc.latitude or (zone.latitude if zone else 40.7128)
            lng = inc.longitude or (zone.longitude if zone else -74.0060)
            color = "#ef4444" if inc.severity == "critical" else "#f97316" if inc.severity == "high" else "#eab308"
            i_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": inc.id,
                    "layer": "incidents",
                    "title": f"Incident: {inc.incident_type.title()}",
                    "incident_type": inc.incident_type,
                    "severity": inc.severity,
                    "status": inc.status,
                    "description": inc.description,
                    "zone_name": zone.name if zone else "Unknown",
                    "color": color,
                    "timestamp": inc.timestamp.isoformat() if inc.timestamp else None,
                },
            })
        layers_data["incidents"] = {"type": "FeatureCollection", "features": i_features}

    # 5. Sensors Layer
    if "sensors" in target_layers:
        sensors = db.query(SensorDevice).limit(100).all()
        s_features = []
        for s in sensors:
            zone = zones.get(s.zone_id)
            lat = s.latitude or (zone.latitude if zone else 40.7128)
            lng = s.longitude or (zone.longitude if zone else -74.0060)
            color = "#10b981" if s.status in ["active", "online"] else "#ef4444" if s.status == "offline" else "#f59e0b"
            s_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": s.id,
                    "layer": "sensors",
                    "device_id": s.device_id,
                    "name": s.name,
                    "sensor_type": s.sensor_type,
                    "status": s.status,
                    "zone_id": s.zone_id,
                    "zone_name": zone.name if zone else None,
                    "color": color,
                    "last_reading_at": s.last_reading_at.isoformat() if s.last_reading_at else None,
                },
            })
        layers_data["sensors"] = {"type": "FeatureCollection", "features": s_features}

    # 6. Water Layer
    if "water" in target_layers:
        water_records = db.query(WaterRecord).order_by(WaterRecord.timestamp.desc()).limit(30).all()
        w_features = []
        for wr in water_records:
            zone = zones.get(wr.zone_id)
            if not zone:
                continue
            lat = (zone.latitude or 40.7128) + 0.002
            lng = (zone.longitude or -74.0060) - 0.002
            w_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": wr.id,
                    "layer": "water",
                    "zone_id": wr.zone_id,
                    "zone_name": zone.name,
                    "title": f"Water Subsystem: {zone.name}",
                    "consumption_liters": wr.consumption_liters,
                    "tank_level_percent": wr.tank_level_percent,
                    "water_quality_index": wr.water_quality_index,
                    "turbidity": wr.turbidity,
                    "status": wr.supply_status,
                    "color": "#38bdf8",
                    "timestamp": wr.timestamp.isoformat() if wr.timestamp else None,
                },
            })
        layers_data["water"] = {"type": "FeatureCollection", "features": w_features}

    # 7. Electricity Layer
    if "electricity" in target_layers:
        elec_records = db.query(ElectricityRecord).order_by(ElectricityRecord.timestamp.desc()).limit(30).all()
        e_features = []
        for er in elec_records:
            zone = zones.get(er.zone_id)
            if not zone:
                continue
            lat = (zone.latitude or 40.7128) - 0.002
            lng = (zone.longitude or -74.0060) + 0.002
            e_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": er.id,
                    "layer": "electricity",
                    "zone_id": er.zone_id,
                    "zone_name": zone.name,
                    "title": f"Power Substation: {zone.name}",
                    "consumption_kwh": er.consumption_kwh,
                    "peak_load_kw": er.peak_load_kw,
                    "building_type": er.building_type,
                    "cost": er.cost,
                    "color": "#eab308",
                    "timestamp": er.timestamp.isoformat() if er.timestamp else None,
                },
            })
        layers_data["electricity"] = {"type": "FeatureCollection", "features": e_features}

    # 8. Waste Layer
    if "waste" in target_layers:
        waste_records = db.query(WasteRecord).order_by(WasteRecord.timestamp.desc()).limit(30).all()
        ws_features = []
        for ws in waste_records:
            zone = zones.get(ws.zone_id)
            if not zone:
                continue
            lat = (zone.latitude or 40.7128) - 0.001
            lng = (zone.longitude or -74.0060) - 0.001
            ws_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "id": ws.id,
                    "layer": "waste",
                    "zone_id": ws.zone_id,
                    "zone_name": zone.name,
                    "title": f"Waste Point: {zone.name}",
                    "waste_type": ws.waste_type,
                    "quantity_kg": ws.quantity_kg,
                    "status": ws.collection_status,
                    "color": "#84cc16",
                    "timestamp": ws.timestamp.isoformat() if ws.timestamp else None,
                },
            })
        layers_data["waste"] = {"type": "FeatureCollection", "features": ws_features}

    if layer and layer != "all":
        return layers_data.get(layer, {"type": "FeatureCollection", "features": []})

    return layers_data


@router.get("/nearby")
def get_nearby_entities(
    lat: float = Query(..., description="Latitude of center point"),
    lng: float = Query(..., description="Longitude of center point"),
    radius_km: float = Query(5.0, ge=0.1, le=50.0, description="Search radius in kilometers"),
    db: Session = Depends(get_db),
):
    """Spatial query to find incidents and sensors within a radius (km) of given latitude and longitude."""
    sensors = db.query(SensorDevice).all()
    incidents = db.query(EmergencyIncident).all()

    nearby_sensors = []
    for s in sensors:
        if s.latitude is not None and s.longitude is not None:
            dist = haversine_distance(lat, lng, s.latitude, s.longitude)
            if dist <= radius_km:
                nearby_sensors.append({
                    "id": s.id,
                    "device_id": s.device_id,
                    "name": s.name,
                    "sensor_type": s.sensor_type,
                    "status": s.status,
                    "latitude": s.latitude,
                    "longitude": s.longitude,
                    "distance_km": round(dist, 2),
                    "last_reading_at": s.last_reading_at.isoformat() if s.last_reading_at else None,
                })

    nearby_sensors.sort(key=lambda x: x["distance_km"])

    nearby_incidents = []
    for inc in incidents:
        if inc.latitude is not None and inc.longitude is not None:
            dist = haversine_distance(lat, lng, inc.latitude, inc.longitude)
            if dist <= radius_km:
                nearby_incidents.append({
                    "id": inc.id,
                    "title": inc.incident_type,
                    "severity": inc.severity,
                    "status": inc.status,
                    "description": inc.description,
                    "latitude": inc.latitude,
                    "longitude": inc.longitude,
                    "distance_km": round(dist, 2),
                    "timestamp": inc.timestamp.isoformat() if inc.timestamp else None,
                })

    nearby_incidents.sort(key=lambda x: x["distance_km"])

    return {
        "center": {"latitude": lat, "longitude": lng},
        "radius_km": radius_km,
        "total_count": len(nearby_sensors) + len(nearby_incidents),
        "sensors": nearby_sensors,
        "incidents": nearby_incidents,
    }


@router.get("/heatmaps")
def get_heatmaps(
    metric: Optional[str] = Query("all", description="traffic, pollution, emergency, or all"),
    db: Session = Depends(get_db),
):
    """Data formatted for heatmap rendering (coordinates + intensity weight for traffic congestion, air pollution, and emergency hotspots)."""
    zones = {z.id: z for z in db.query(CityZone).all()}
    result: Dict[str, List[Dict[str, Any]]] = {
        "traffic": [],
        "pollution": [],
        "emergency": [],
    }

    # 1. Traffic Congestion Heatmap
    if metric in ["all", "traffic"]:
        traffic_records = db.query(TrafficRecord).order_by(TrafficRecord.timestamp.desc()).limit(40).all()
        for tr in traffic_records:
            zone = zones.get(tr.zone_id)
            if not zone:
                continue
            weight = 0.2
            if tr.congestion_level == "severe":
                weight = 1.0
            elif tr.congestion_level == "high":
                weight = 0.75
            elif tr.congestion_level == "moderate":
                weight = 0.5

            lat = (zone.latitude or 40.7128) + ((tr.id % 5) - 2) * 0.003
            lng = (zone.longitude or -74.0060) + ((tr.id % 5) - 2) * 0.003
            result["traffic"].append({
                "lat": lat,
                "lng": lng,
                "intensity": weight,
                "label": f"{zone.name} ({tr.congestion_level} congestion)",
                "zone_id": zone.id,
            })

    # 2. Air Pollution Heatmap
    if metric in ["all", "pollution"]:
        pollution_records = db.query(PollutionRecord).order_by(PollutionRecord.timestamp.desc()).limit(40).all()
        for pr in pollution_records:
            zone = zones.get(pr.zone_id)
            if not zone:
                continue
            aqi = pr.aqi or 50.0
            # Scale AQI 0..300 to 0.1..1.0
            weight = min(1.0, max(0.1, round(aqi / 300.0, 2)))
            lat = (zone.latitude or 40.7128) + ((pr.id % 3) - 1) * 0.004
            lng = (zone.longitude or -74.0060) + ((pr.id % 4) - 2) * 0.004
            result["pollution"].append({
                "lat": lat,
                "lng": lng,
                "intensity": weight,
                "label": f"{zone.name} (AQI: {aqi})",
                "zone_id": zone.id,
            })

    # 3. Emergency Hotspots Heatmap
    if metric in ["all", "emergency"]:
        incidents = db.query(EmergencyIncident).filter(
            EmergencyIncident.status.in_(["reported", "dispatched", "on_scene"])
        ).limit(30).all()
        for inc in incidents:
            zone = zones.get(inc.zone_id)
            lat = inc.latitude or (zone.latitude if zone else 40.7128)
            lng = inc.longitude or (zone.longitude if zone else -74.0060)
            weight = 0.4
            if inc.severity == "critical":
                weight = 1.0
            elif inc.severity == "high":
                weight = 0.8
            elif inc.severity == "medium":
                weight = 0.6

            result["emergency"].append({
                "lat": lat,
                "lng": lng,
                "intensity": weight,
                "label": f"{inc.incident_type} ({inc.severity})",
                "zone_id": inc.zone_id,
            })

    if metric != "all" and metric in result:
        return result[metric]

    return result
