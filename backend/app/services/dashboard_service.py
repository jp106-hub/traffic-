from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.city import CityZone
from app.models.sensor import SensorDevice
from app.models.traffic import TrafficRecord
from app.models.environment import PollutionRecord
from app.models.weather import WeatherRecord
from app.models.emergency import AccidentReport, EmergencyIncident
from app.models.electricity import ElectricityRecord
from app.models.water import WaterRecord
from app.models.waste import WasteRecord
from app.models.complaint import Complaint
from app.models.notification import Notification
from app.models.user import User


class DashboardService:
    @staticmethod
    def get_stats(db: Session) -> dict:
        total_zones = db.query(func.count(CityZone.id)).scalar() or 0
        total_sensors = db.query(func.count(SensorDevice.id)).scalar() or 0
        active_sensors = (
            db.query(func.count(SensorDevice.id))
            .filter(SensorDevice.status == "active")
            .scalar()
            or 0
        )
        total_traffic = db.query(func.count(TrafficRecord.id)).scalar() or 0
        avg_aqi = db.query(func.avg(PollutionRecord.aqi)).scalar()
        total_pollution = db.query(func.count(PollutionRecord.id)).scalar() or 0
        total_weather = db.query(func.count(WeatherRecord.id)).scalar() or 0

        active_incidents = (
            db.query(func.count(EmergencyIncident.id))
            .filter(EmergencyIncident.status.notin_(["resolved", "closed"]))
            .scalar()
            or 0
        )
        active_accidents = (
            db.query(func.count(AccidentReport.id))
            .filter(AccidentReport.status.notin_(["resolved", "closed"]))
            .scalar()
            or 0
        )
        total_incidents = (
            (db.query(func.count(EmergencyIncident.id)).scalar() or 0)
            + (db.query(func.count(AccidentReport.id)).scalar() or 0)
        )

        total_electricity = db.query(func.count(ElectricityRecord.id)).scalar() or 0
        total_elec_kwh = db.query(func.sum(ElectricityRecord.consumption_kwh)).scalar()

        total_water = db.query(func.count(WaterRecord.id)).scalar() or 0
        total_water_liters = db.query(func.sum(WaterRecord.consumption_liters)).scalar()

        total_waste = db.query(func.count(WasteRecord.id)).scalar() or 0
        total_complaints = db.query(func.count(Complaint.id)).scalar() or 0
        total_notifications = db.query(func.count(Notification.id)).scalar() or 0
        total_users = db.query(func.count(User.id)).scalar() or 0

        avg_speed = db.query(func.avg(TrafficRecord.avg_speed)).scalar()

        return {
            "total_zones": total_zones,
            "total_sensors": total_sensors,
            "active_sensors": active_sensors,
            "total_traffic_records": total_traffic,
            "avg_aqi": round(float(avg_aqi), 2) if avg_aqi else None,
            "total_pollution_records": total_pollution,
            "total_weather_records": total_weather,
            "active_incidents": active_incidents + active_accidents,
            "total_incidents": total_incidents,
            "total_electricity_records": total_electricity,
            "total_water_records": total_water,
            "total_waste_records": total_waste,
            "total_complaints": total_complaints,
            "total_notifications": total_notifications,
            "total_users": total_users,
            "avg_traffic_speed": round(float(avg_speed), 2) if avg_speed else None,
            "total_electricity_consumption": round(float(total_elec_kwh), 2) if total_elec_kwh else 0.0,
            "total_water_consumption": round(float(total_water_liters), 2) if total_water_liters else 0.0,
        }

    @staticmethod
    def get_summary(db: Session) -> dict:
        stats = DashboardService.get_stats(db)

        recent_accidents = (
            db.query(AccidentReport)
            .order_by(AccidentReport.timestamp.desc())
            .limit(5)
            .all()
        )
        recent_emergencies = (
            db.query(EmergencyIncident)
            .order_by(EmergencyIncident.timestamp.desc())
            .limit(5)
            .all()
        )

        recent_incidents = []
        for a in recent_accidents:
            recent_incidents.append({
                "id": a.id,
                "type": "accident",
                "title": a.title,
                "severity": a.severity,
                "status": a.status,
                "timestamp": a.timestamp.isoformat() if a.timestamp else None,
            })
        for e in recent_emergencies:
            recent_incidents.append({
                "id": e.id,
                "type": "emergency",
                "title": e.incident_type,
                "severity": e.severity,
                "status": e.status,
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
            })

        zones = db.query(CityZone).filter(CityZone.is_active == True).all()
        zone_summary = [
            {"id": z.id, "name": z.name, "code": z.code, "population": z.population}
            for z in zones
        ]

        return {
            "stats": stats,
            "recent_incidents": recent_incidents,
            "zone_summary": zone_summary,
        }
