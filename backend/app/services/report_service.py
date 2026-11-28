import csv
import io
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session

from app.core.storage import storage_manager
from app.models.report import Report
from app.models.city import CityZone
from app.models.traffic import TrafficRecord
from app.models.environment import PollutionRecord
from app.models.weather import WeatherRecord
from app.models.emergency import EmergencyIncident, AccidentReport
from app.models.electricity import ElectricityRecord
from app.models.water import WaterRecord
from app.models.waste import WasteRecord
from app.models.sensor import SensorDevice


class ReportService:
    VALID_TYPES = [
        "traffic",
        "environmental",
        "weather",
        "incidents",
        "electricity",
        "water",
        "waste",
        "sensors",
        "executive",
    ]

    def _normalize_type(self, raw_type: str) -> str:
        t = (raw_type or "").lower().strip()
        if "traffic" in t:
            return "traffic"
        if "env" in t or "air" in t or "pollut" in t:
            return "environmental"
        if "weather" in t or "climate" in t:
            return "weather"
        if "incident" in t or "accident" in t or "emerg" in t:
            return "incidents"
        if "elec" in t or "energy" in t or "power" in t:
            return "electricity"
        if "water" in t or "flood" in t:
            return "water"
        if "waste" in t or "sanit" in t:
            return "waste"
        if "sensor" in t or "iot" in t or "device" in t:
            return "sensors"
        return "executive"

    def generate_report(
        self,
        db: Session,
        title: str,
        report_type: str,
        format_type: str = "json",
        zone_id: Optional[int] = None,
        date_range: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> Report:
        norm_type = self._normalize_type(report_type)
        fmt = (format_type or "json").lower().strip()
        if fmt not in ["csv", "json", "html", "pdf"]:
            fmt = "json"

        zones = {z.id: z for z in db.query(CityZone).all()}
        zone_name = zones[zone_id].name if zone_id and zone_id in zones else "All Municipal Zones"
        now = datetime.now(timezone.utc)

        # 1. Fetch domain-specific records & compute summaries
        data: Dict[str, Any] = {
            "metadata": {
                "report_title": title,
                "domain_type": norm_type,
                "format": fmt,
                "zone_id": zone_id,
                "zone_name": zone_name,
                "date_range": date_range or "Current System Horizon",
                "generated_at": now.isoformat(),
            },
            "summary": {},
            "records": [],
        }

        if norm_type == "traffic":
            query = db.query(TrafficRecord).order_by(TrafficRecord.timestamp.desc())
            if zone_id:
                query = query.filter(TrafficRecord.zone_id == zone_id)
            records = query.limit(100).all()

            total_vehicles = sum(r.vehicle_count or 0 for r in records)
            avg_speed = (
                round(sum(r.avg_speed or 0 for r in records) / len(records), 1)
                if records
                else 0.0
            )
            severe_count = sum(1 for r in records if r.congestion_level == "severe")
            data["summary"] = {
                "total_records_analyzed": len(records),
                "total_vehicle_volume": total_vehicles,
                "average_city_speed_kmh": avg_speed,
                "severe_gridlocks_detected": severe_count,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else f"Zone {r.zone_id}",
                    "vehicle_count": r.vehicle_count,
                    "avg_speed": r.avg_speed,
                    "congestion_level": r.congestion_level,
                    "road_condition": r.road_condition,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in records
            ]

        elif norm_type == "environmental":
            query = db.query(PollutionRecord).order_by(PollutionRecord.timestamp.desc())
            if zone_id:
                query = query.filter(PollutionRecord.zone_id == zone_id)
            records = query.limit(100).all()

            avg_aqi = round(sum(r.aqi or 0 for r in records) / len(records), 1) if records else 0.0
            avg_pm25 = round(sum(r.pm25 or 0 for r in records) / len(records), 1) if records else 0.0
            unhealthy_count = sum(1 for r in records if (r.aqi or 0) > 150)
            data["summary"] = {
                "total_stations_reported": len(records),
                "average_aqi": avg_aqi,
                "average_pm25_ug_m3": avg_pm25,
                "unhealthy_exceedances": unhealthy_count,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else f"Zone {r.zone_id}",
                    "aqi": r.aqi,
                    "pm25": r.pm25,
                    "pm10": r.pm10,
                    "co2": r.co2,
                    "temperature": r.temperature,
                    "humidity": r.humidity,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in records
            ]

        elif norm_type == "weather":
            query = db.query(WeatherRecord).order_by(WeatherRecord.timestamp.desc())
            if zone_id:
                query = query.filter(WeatherRecord.zone_id == zone_id)
            records = query.limit(50).all()

            avg_temp = round(sum(r.temperature or 0 for r in records) / len(records), 1) if records else 0.0
            avg_hum = round(sum(r.humidity or 0 for r in records) / len(records), 1) if records else 0.0
            total_rain = round(sum(r.rainfall or 0 for r in records), 1)
            data["summary"] = {
                "stations_reporting": len(records),
                "average_temperature_c": avg_temp,
                "average_humidity_pct": avg_hum,
                "cumulative_rainfall_mm": total_rain,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else f"Zone {r.zone_id}",
                    "temperature": r.temperature,
                    "humidity": r.humidity,
                    "wind_speed": r.wind_speed,
                    "rainfall": r.rainfall,
                    "condition": r.weather_condition,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in records
            ]

        elif norm_type == "incidents":
            query = db.query(EmergencyIncident).order_by(EmergencyIncident.timestamp.desc())
            if zone_id:
                query = query.filter(EmergencyIncident.zone_id == zone_id)
            records = query.limit(100).all()

            active_count = sum(1 for r in records if r.status in ["reported", "dispatched", "on_scene"])
            critical_count = sum(1 for r in records if r.severity == "critical")
            data["summary"] = {
                "total_incidents_logged": len(records),
                "active_unresolved_emergencies": active_count,
                "critical_incidents": critical_count,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else f"Zone {r.zone_id}",
                    "type": r.incident_type,
                    "severity": r.severity,
                    "status": r.status,
                    "description": r.description,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in records
            ]

        elif norm_type == "electricity":
            query = db.query(ElectricityRecord).order_by(ElectricityRecord.timestamp.desc())
            if zone_id:
                query = query.filter(ElectricityRecord.zone_id == zone_id)
            records = query.limit(100).all()

            total_kwh = round(sum(r.consumption_kwh or 0 for r in records), 2)
            max_peak = round(max((r.peak_load_kw or 0 for r in records), default=0.0), 1)
            total_cost = round(sum(r.cost or 0 for r in records), 2)
            data["summary"] = {
                "feeders_monitored": len(records),
                "total_consumption_kwh": total_kwh,
                "peak_grid_demand_kw": max_peak,
                "aggregate_utility_cost_usd": total_cost,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else f"Zone {r.zone_id}",
                    "consumption_kwh": r.consumption_kwh,
                    "peak_load_kw": r.peak_load_kw,
                    "building_type": r.building_type,
                    "cost": r.cost,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in records
            ]

        elif norm_type == "water":
            query = db.query(WaterRecord).order_by(WaterRecord.timestamp.desc())
            if zone_id:
                query = query.filter(WaterRecord.zone_id == zone_id)
            records = query.limit(100).all()

            total_liters = round(sum(r.consumption_liters or 0 for r in records), 1)
            avg_tank = round(sum(r.tank_level_percent or 0 for r in records) / len(records), 1) if records else 0.0
            avg_turbidity = round(sum(r.turbidity or 0 for r in records) / len(records), 2) if records else 0.0
            data["summary"] = {
                "nodes_monitored": len(records),
                "total_water_dispatched_liters": total_liters,
                "average_reservoir_level_pct": avg_tank,
                "average_turbidity_ntu": avg_turbidity,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else f"Zone {r.zone_id}",
                    "consumption_liters": r.consumption_liters,
                    "tank_level_percent": r.tank_level_percent,
                    "ph_level": r.ph_level,
                    "turbidity": r.turbidity,
                    "supply_status": r.supply_status,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in records
            ]

        elif norm_type == "waste":
            query = db.query(WasteRecord).order_by(WasteRecord.timestamp.desc())
            if zone_id:
                query = query.filter(WasteRecord.zone_id == zone_id)
            records = query.limit(100).all()

            total_kg = round(sum(r.quantity_kg or 0 for r in records), 1)
            completed_collections = sum(1 for r in records if r.collection_status == "completed")
            data["summary"] = {
                "dumpster_sites_reported": len(records),
                "total_waste_collected_kg": total_kg,
                "collections_completed": completed_collections,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else f"Zone {r.zone_id}",
                    "waste_type": r.waste_type,
                    "quantity_kg": r.quantity_kg,
                    "status": r.collection_status,
                    "collector": r.collector_name,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in records
            ]

        elif norm_type == "sensors":
            query = db.query(SensorDevice)
            if zone_id:
                query = query.filter(SensorDevice.zone_id == zone_id)
            records = query.limit(100).all()

            online_count = sum(1 for r in records if r.status in ["active", "online"])
            maint_count = sum(1 for r in records if r.status == "maintenance")
            offline_count = sum(1 for r in records if r.status == "offline")
            data["summary"] = {
                "total_iot_sensors": len(records),
                "online_sensors": online_count,
                "maintenance_required": maint_count,
                "offline_sensors": offline_count,
            }
            data["records"] = [
                {
                    "id": r.id,
                    "device_id": r.device_id,
                    "name": r.name,
                    "type": r.sensor_type,
                    "zone": zones[r.zone_id].name if r.zone_id in zones else None,
                    "status": r.status,
                    "last_reading": r.last_reading_at.isoformat() if r.last_reading_at else None,
                }
                for r in records
            ]

        else:  # executive smart city health report
            total_zones = len(zones)
            total_sensors = db.query(SensorDevice).count()
            active_inc = db.query(EmergencyIncident).filter(EmergencyIncident.status.in_(["reported", "dispatched"])).count()
            avg_aqi = round(sum(r.aqi or 50 for r in db.query(PollutionRecord).limit(10).all()) / 10, 1)

            data["summary"] = {
                "active_municipal_zones": total_zones,
                "active_iot_sensors": total_sensors,
                "unresolved_emergencies": active_inc,
                "citywide_average_aqi": avg_aqi,
                "system_health_status": "OPTIMAL" if active_inc == 0 and avg_aqi < 100 else "ELEVATED VIGILANCE",
            }
            data["records"] = [
                {
                    "zone_id": z.id,
                    "name": z.name,
                    "code": z.code,
                    "type": z.zone_type,
                    "population": z.population,
                    "area_sq_km": z.area_sq_km,
                }
                for z in zones.values()
            ]

        # 2. Build File Output
        timestamp_int = int(now.timestamp())
        safe_title = "".join(c if c.isalnum() else "_" for c in title.lower())
        file_ext = "html" if fmt in ["html", "pdf"] else fmt
        filename = f"{norm_type}_{safe_title}_{timestamp_int}.{file_ext}"

        if fmt == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["# SMART CITY INTELLIGENCE REPORT", title])
            writer.writerow(["# Domain", norm_type])
            writer.writerow(["# Generated At", now.isoformat()])
            writer.writerow([])
            writer.writerow(["--- SUMMARY METRICS ---"])
            for k, v in data["summary"].items():
                writer.writerow([k, v])
            writer.writerow([])
            writer.writerow(["--- DETAILED RECORDS ---"])
            if data["records"]:
                headers = list(data["records"][0].keys())
                writer.writerow(headers)
                for rec in data["records"]:
                    writer.writerow([rec.get(h, "") for h in headers])
            content_str = output.getvalue()
            stored_path = storage_manager.save_file(filename, content_str)

        elif fmt == "json":
            content_str = json.dumps(data, indent=2, default=str)
            stored_path = storage_manager.save_file(filename, content_str)

        else:  # html / pdf
            html_content = self._render_html_report(title, norm_type, zone_name, now, data["summary"], data["records"])
            stored_path = storage_manager.save_file(filename, html_content)

        # 3. Save Report in DB
        report_record = Report(
            title=title,
            report_type=norm_type,
            format=fmt,
            file_path=stored_path,
            generated_by=user_id,
            parameters=json.dumps({"zone_id": zone_id, "date_range": date_range, "domain": norm_type}),
            created_at=now,
        )
        db.add(report_record)
        db.commit()
        db.refresh(report_record)
        return report_record

    def _render_html_report(
        self,
        title: str,
        domain: str,
        zone_name: str,
        now: datetime,
        summary: Dict[str, Any],
        records: List[Dict[str, Any]],
    ) -> str:
        summary_cards = "".join(
            f"""
            <div class="kpi-card">
              <div class="kpi-label">{k.replace('_', ' ').title()}</div>
              <div class="kpi-value">{v}</div>
            </div>
            """
            for k, v in summary.items()
        )

        table_headers = ""
        table_rows = ""
        if records:
            headers = list(records[0].keys())
            table_headers = "".join(f"<th>{h.replace('_', ' ').upper()}</th>" for h in headers)
            for r in records[:50]:
                row_cells = "".join(f"<td>{r.get(h, '')}</td>" for h in headers)
                table_rows += f"<tr>{row_cells}</tr>"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{title} - Municipal Briefing</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: #0b0f19; color: #f3f4f6; padding: 40px; margin: 0; }}
    .header {{ border-bottom: 2px solid #1f2937; padding-bottom: 24px; margin-bottom: 32px; display: flex; justify-content: space-between; align-items: flex-end; }}
    .title {{ font-size: 28px; font-weight: 800; color: #ffffff; margin: 0 0 6px 0; }}
    .subtitle {{ font-size: 14px; color: #9ca3af; margin: 0; }}
    .badge {{ background: #2563eb; color: #fff; padding: 4px 12px; border-radius: 9999px; font-size: 12px; font-weight: 600; text-transform: uppercase; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 32px; }}
    .kpi-card {{ background: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 20px; }}
    .kpi-label {{ font-size: 11px; font-weight: 700; text-transform: uppercase; color: #9ca3af; margin-bottom: 8px; }}
    .kpi-value {{ font-size: 24px; font-weight: 800; color: #38bdf8; }}
    .section-title {{ font-size: 18px; font-weight: 700; margin: 32px 0 16px 0; color: #e5e7eb; }}
    table {{ width: 100%; border-collapse: collapse; background: #111827; border-radius: 12px; overflow: hidden; font-size: 13px; }}
    th {{ background: #1f2937; color: #9ca3af; padding: 12px 16px; text-align: left; font-weight: 600; }}
    td {{ padding: 12px 16px; border-top: 1px solid #1f2937; color: #d1d5db; }}
    tr:hover {{ background: #1a2234; }}
    .footer {{ margin-top: 48px; padding-top: 16px; border-top: 1px solid #1f2937; font-size: 12px; color: #6b7280; text-align: center; }}
    @media print {{ body {{ background: #fff; color: #111; padding: 20px; }} .kpi-card {{ border: 1px solid #ccc; }} th {{ background: #eee; color: #333; }} td {{ color: #222; }} }}
  </style>
</head>
<body>
  <div class="header">
    <div>
      <h1 class="title">{title}</h1>
      <p class="subtitle">Zone Sector: {zone_name} | Compiled: {now.strftime('%B %d, %Y - %H:%M:%S UTC')}</p>
    </div>
    <span class="badge">{domain} Domain</span>
  </div>

  <div class="kpi-grid">
    {summary_cards}
  </div>

  <h2 class="section-title">Telemetry & Incident Log</h2>
  <table>
    <thead><tr>{table_headers}</tr></thead>
    <tbody>{table_rows}</tbody>
  </table>

  <div class="footer">
    Smart City Intelligence & Urban Operations Command Platform &bull; Certified Municipal Audit
  </div>
</body>
</html>
"""


report_service = ReportService()
