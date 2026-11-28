import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.environment import PollutionRecord
from app.models.traffic import TrafficRecord
from app.models.emergency import EmergencyIncident
from app.models.water import WaterRecord
from app.models.electricity import ElectricityRecord
from app.models.sensor import SensorDevice
from app.models.city import CityZone

logger = logging.getLogger("alert_service")


class AlertEvaluationEngine:
    def evaluate_all(self, db: Session) -> Dict[str, Any]:
        """
        Scans all urban telemetry domains and generates actionable alerts for abnormal thresholds:
        - Critical AQI > 150 (severity: high/critical)
        - Severe Traffic Congestion > 85% / severe (severity: high)
        - Active emergency incidents (severity: critical)
        - Water tank level < 20% or turbidity > 5 NTU (severity: high)
        - High electricity peak load > 90% (severity: medium)
        - Offline sensors (last communication > 4 hours) (severity: medium)
        """
        now = datetime.now(timezone.utc)
        created_notifications: List[Notification] = []
        zones = {z.id: z for z in db.query(CityZone).all()}

        # Helper to avoid spamming duplicates created in the last 60 minutes
        recent_threshold = now - timedelta(minutes=60)
        recent_titles = set(
            row[0] for row in db.query(Notification.title).filter(
                Notification.created_at >= recent_threshold
            ).all()
        )

        def add_alert(title: str, message: str, category: str, severity: str):
            if title in recent_titles:
                return
            notif = Notification(
                title=title,
                message=message,
                category=category,
                severity=severity,
                is_read=False,
                created_at=now,
            )
            db.add(notif)
            recent_titles.add(title)
            created_notifications.append(notif)

        # 1. Air Quality / Environment Check
        latest_pollution = (
            db.query(PollutionRecord)
            .order_by(PollutionRecord.timestamp.desc())
            .limit(20)
            .all()
        )
        seen_zones = set()
        for pr in latest_pollution:
            if pr.zone_id in seen_zones:
                continue
            seen_zones.add(pr.zone_id)
            zone_name = zones.get(pr.zone_id).name if zones.get(pr.zone_id) else f"Zone {pr.zone_id}"
            aqi = pr.aqi or 0
            if aqi > 200:
                add_alert(
                    title=f"Critical AQI Alarm: {zone_name}",
                    message=f"Hazardous Air Quality Index recorded at {aqi:.1f} (PM2.5: {pr.pm25} ug/m3). Municipal air quality protocol triggered.",
                    category="environment",
                    severity="critical",
                )
            elif aqi > 150:
                add_alert(
                    title=f"High AQI Warning: {zone_name}",
                    message=f"Unhealthy Air Quality Index of {aqi:.1f} registered in {zone_name}. Sensitive groups advised indoors.",
                    category="environment",
                    severity="high",
                )

        # 2. Traffic Congestion Check
        latest_traffic = (
            db.query(TrafficRecord)
            .order_by(TrafficRecord.timestamp.desc())
            .limit(20)
            .all()
        )
        seen_zones.clear()
        for tr in latest_traffic:
            if tr.zone_id in seen_zones:
                continue
            seen_zones.add(tr.zone_id)
            zone_name = zones.get(tr.zone_id).name if zones.get(tr.zone_id) else f"Zone {tr.zone_id}"
            if tr.congestion_level == "severe" or (tr.avg_speed and tr.avg_speed < 18):
                add_alert(
                    title=f"Severe Congestion Gridlock: {zone_name}",
                    message=f"Gridlock alert on main arterial routes in {zone_name}. Average traffic flow down to {tr.avg_speed or 15} km/h.",
                    category="traffic",
                    severity="high",
                )

        # 3. Active Emergency Incidents
        active_incidents = (
            db.query(EmergencyIncident)
            .filter(EmergencyIncident.status.in_(["reported", "dispatched", "on_scene"]))
            .all()
        )
        for inc in active_incidents:
            zone_name = zones.get(inc.zone_id).name if zones.get(inc.zone_id) else "Municipal Sector"
            if inc.severity in ["critical", "high"]:
                add_alert(
                    title=f"Emergency Alert: {inc.incident_type.title()} in {zone_name}",
                    message=f"Active emergency [{inc.severity.upper()}]: {inc.description or 'Immediate emergency response dispatched.'}",
                    category="emergency",
                    severity="critical" if inc.severity == "critical" else "high",
                )

        # 4. Water Resources (Tank Level & Turbidity)
        latest_water = (
            db.query(WaterRecord)
            .order_by(WaterRecord.timestamp.desc())
            .limit(20)
            .all()
        )
        seen_zones.clear()
        for wr in latest_water:
            if wr.zone_id in seen_zones:
                continue
            seen_zones.add(wr.zone_id)
            zone_name = zones.get(wr.zone_id).name if zones.get(wr.zone_id) else f"Zone {wr.zone_id}"
            if wr.tank_level_percent is not None and wr.tank_level_percent < 20.0:
                add_alert(
                    title=f"Low Water Reservoir Alarm: {zone_name}",
                    message=f"Primary storage tank level is critical at {wr.tank_level_percent:.1f}%. Auxiliary pump engagement required.",
                    category="water",
                    severity="high",
                )
            if wr.turbidity is not None and wr.turbidity > 5.0:
                add_alert(
                    title=f"Turbidity Anomaly Alert: {zone_name}",
                    message=f"Potable water turbidity exceeds safety limit: {wr.turbidity:.2f} NTU. Filtration backwash advised.",
                    category="water",
                    severity="high",
                )

        # 5. Electricity High Peak Load (>90% / >400 kW)
        latest_elec = (
            db.query(ElectricityRecord)
            .order_by(ElectricityRecord.timestamp.desc())
            .limit(20)
            .all()
        )
        seen_zones.clear()
        for er in latest_elec:
            if er.zone_id in seen_zones:
                continue
            seen_zones.add(er.zone_id)
            zone_name = zones.get(er.zone_id).name if zones.get(er.zone_id) else f"Zone {er.zone_id}"
            if er.peak_load_kw is not None and er.peak_load_kw > 400.0:
                add_alert(
                    title=f"Substation Peak Load Warning: {zone_name}",
                    message=f"Grid substation reached peak demand of {er.peak_load_kw:.1f} kW (>90% threshold). Automated balancing engaged.",
                    category="electricity",
                    severity="medium",
                )

        # 6. Offline Sensors (no comms > 4 hours or status == 'offline')
        cutoff = now - timedelta(hours=4)
        offline_sensors = (
            db.query(SensorDevice)
            .filter(
                (SensorDevice.status == "offline")
                | ((SensorDevice.last_reading_at.is_not(None)) & (SensorDevice.last_reading_at < cutoff))
            )
            .limit(10)
            .all()
        )
        for s in offline_sensors:
            zone_name = zones.get(s.zone_id).name if zones.get(s.zone_id) else "Citywide"
            add_alert(
                title=f"Sensor Fleet Warning: {s.name} Offline",
                message=f"Telemetry lost for sensor {s.device_id} ({s.sensor_type}) in {zone_name}. Field technician dispatch suggested.",
                category="sensors",
                severity="medium",
            )

        db.commit()

        return {
            "success": True,
            "evaluated_at": now.isoformat(),
            "new_alerts_count": len(created_notifications),
            "alerts": [
                {
                    "id": n.id,
                    "title": n.title,
                    "category": n.category,
                    "severity": n.severity,
                    "created_at": n.created_at.isoformat() if n.created_at else None,
                }
                for n in created_notifications
            ],
        }


alert_engine = AlertEvaluationEngine()
